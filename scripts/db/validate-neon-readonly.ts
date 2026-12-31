import { pathToFileURL } from 'node:url';
import { Client } from 'pg';

const CONNECTION_TIMEOUT_MS = 30_000;

type ValidationEnvironment = Record<string, string | undefined>;
type ClientOptions = {
  connectionString: string;
  ssl: { rejectUnauthorized: true };
  connectionTimeoutMillis: number;
  application_name: string;
};
type ValidationClient = {
  connect(): Promise<unknown>;
  query(query: string): Promise<{ rows: Record<string, unknown>[] }>;
  end(): Promise<void>;
};
export type OperationStage =
  | 'connect'
  | 'begin-read-only'
  | 'database-identity'
  | 'postgis-check'
  | 'postgis-resolution'
  | 'privilege-check'
  | 'schema-check'
  | 'table-check'
  | 'rollback'
  | 'client-close';
export type ErrorCategory =
  | 'DNS resolution'
  | 'connection refused'
  | 'connection timeout'
  | 'TLS/certificate'
  | 'authentication'
  | 'authorization'
  | 'PostgreSQL query error'
  | 'unknown';
export type SafeFailureDetails = {
  stage: OperationStage;
  category: ErrorCategory;
  reason?:
    | 'identity_row_count'
    | 'session_user_mismatch'
    | 'current_user_mismatch'
    | 'database_mismatch'
    | 'transaction_not_read_only'
    | 'effective_schemas_invalid'
    | 'identity_query_error';
  code?: string;
  syscall?: string;
  timeoutReached: boolean;
};

const ERROR_CODE_CATEGORIES = new Map<string, ErrorCategory>([
  ['ENOTFOUND', 'DNS resolution'],
  ['EAI_AGAIN', 'DNS resolution'],
  ['EAI_FAIL', 'DNS resolution'],
  ['EAI_NONAME', 'DNS resolution'],
  ['ECONNREFUSED', 'connection refused'],
  ['ETIMEDOUT', 'connection timeout'],
  ['ERR_TLS_CERT_ALTNAME_INVALID', 'TLS/certificate'],
  ['CERT_HAS_EXPIRED', 'TLS/certificate'],
  ['CERT_NOT_YET_VALID', 'TLS/certificate'],
  ['DEPTH_ZERO_SELF_SIGNED_CERT', 'TLS/certificate'],
  ['SELF_SIGNED_CERT_IN_CHAIN', 'TLS/certificate'],
  ['UNABLE_TO_VERIFY_LEAF_SIGNATURE', 'TLS/certificate'],
  ['ERR_SSL_TLSV1_ALERT_UNKNOWN_CA', 'TLS/certificate'],
  ['ERR_SSL_SSLV3_ALERT_BAD_CERTIFICATE', 'TLS/certificate'],
  ['28P01', 'authentication'],
  ['28000', 'authentication'],
  ['28P02', 'authentication'],
  ['42501', 'authorization'],
  ['42601', 'PostgreSQL query error'],
  ['42703', 'PostgreSQL query error'],
  ['42P01', 'PostgreSQL query error'],
  ['42883', 'PostgreSQL query error'],
  ['3F000', 'PostgreSQL query error'],
  ['22012', 'PostgreSQL query error'],
  ['22023', 'PostgreSQL query error'],
  ['23502', 'PostgreSQL query error'],
  ['23503', 'PostgreSQL query error'],
  ['23505', 'PostgreSQL query error'],
  ['23514', 'PostgreSQL query error'],
  ['25006', 'PostgreSQL query error'],
  ['25P02', 'PostgreSQL query error'],
  ['0A000', 'PostgreSQL query error'],
]);
const SAFE_SYSCALLS = new Set(['getaddrinfo', 'connect', 'read', 'write']);
const QUERY_STAGES = new Set<OperationStage>([
  'database-identity',
  'postgis-check',
  'postgis-resolution',
  'privilege-check',
  'schema-check',
  'table-check',
]);

const EXPECTED_DATABASE = 'neondb';
const EXPECTED_ROLE = 'blasa_phase2632_migrator';
const EXPECTED_POSTGIS_VERSION = '3.6.4';
const EXPECTED_POSTGIS_SCHEMA = 'public';
export const PREFLIGHT_SUCCESS_STATUS =
  'PREFLIGHT PASSED — AWAITING EXPLICIT MIGRATION APPROVAL';
const EXPECTED_TABLES = [
  'boundary_candidate',
  'osm_feature',
  'source_snapshot',
] as const;

function requireSingleRow(
  rows: Record<string, unknown>[],
  stage: OperationStage,
  reason?: SafeFailureDetails['reason'],
): Record<string, unknown> {
  if (!Array.isArray(rows) || rows.length !== 1) {
    throw new SafeValidationError({
      stage,
      category: 'unknown',
      ...(reason ? { reason } : {}),
      timeoutReached: false,
    });
  }
  return rows[0];
}

function requirePreflightCondition(
  condition: boolean,
  stage: OperationStage,
  reason?: SafeFailureDetails['reason'],
): void {
  if (!condition) {
    throw new SafeValidationError({
      stage,
      category: 'unknown',
      ...(reason ? { reason } : {}),
      timeoutReached: false,
    });
  }
}

export class SafeValidationError extends Error {
  readonly details: SafeFailureDetails;

  constructor(details: SafeFailureDetails) {
    super('Read-only Neon validation failed.');
    this.details = details;
    this.name = 'SafeValidationError';
  }
}

export function classifySafeFailure(
  error: unknown,
  stage: OperationStage,
  timeoutReached = false,
): SafeFailureDetails {
  const candidateCode =
    error &&
    typeof error === 'object' &&
    'code' in error &&
    typeof error.code === 'string'
      ? error.code
      : undefined;
  const knownCategory = candidateCode
    ? ERROR_CODE_CATEGORIES.get(candidateCode)
    : undefined;
  const syscallCandidate =
    error &&
    typeof error === 'object' &&
    'syscall' in error &&
    typeof error.syscall === 'string'
      ? error.syscall
      : undefined;

  let category: ErrorCategory = 'unknown';
  if (knownCategory === 'DNS resolution' && stage === 'connect') {
    category = knownCategory;
  } else if (knownCategory === 'connection refused' && stage === 'connect') {
    category = knownCategory;
  } else if (knownCategory === 'connection timeout' && stage === 'connect') {
    category = knownCategory;
    timeoutReached = true;
  } else if (knownCategory === 'TLS/certificate' && stage === 'connect') {
    category = knownCategory;
  } else if (knownCategory === 'authentication' && stage === 'connect') {
    category = knownCategory;
  } else if (knownCategory === 'authorization' && stage !== 'connect') {
    category = knownCategory;
  } else if (
    knownCategory === 'PostgreSQL query error' &&
    QUERY_STAGES.has(stage)
  ) {
    category = knownCategory;
  } else if (timeoutReached && stage === 'connect') {
    category = 'connection timeout';
  }

  return {
    stage,
    category,
    ...(knownCategory ? { code: candidateCode } : {}),
    ...(syscallCandidate && SAFE_SYSCALLS.has(syscallCandidate)
      ? { syscall: syscallCandidate }
      : {}),
    timeoutReached,
  };
}

export function createValidationClientOptions(
  env: ValidationEnvironment,
): ClientOptions {
  const connectionString = env.DATABASE_URL_UNPOOLED?.trim();
  if (!connectionString) {
    throw new Error(
      'DATABASE_URL_UNPOOLED is required for read-only validation.',
    );
  }

  const expectedHostname = env.BLASA_VALIDATION_DB_HOST?.trim().toLowerCase();
  if (!expectedHostname) {
    throw new Error(
      'BLASA_VALIDATION_DB_HOST must be configured from trusted Neon branch metadata.',
    );
  }
  if (
    !/^[a-z0-9.-]+$/.test(expectedHostname) ||
    expectedHostname.includes('-pooler')
  ) {
    throw new Error(
      'BLASA_VALIDATION_DB_HOST must be an exact direct hostname.',
    );
  }

  let parsed: URL;
  try {
    parsed = new URL(connectionString);
  } catch {
    throw new Error('DATABASE_URL_UNPOOLED is not a valid PostgreSQL URL.');
  }
  if (
    !['postgres:', 'postgresql:'].includes(parsed.protocol) ||
    !parsed.hostname
  ) {
    throw new Error(
      'DATABASE_URL_UNPOOLED must be a PostgreSQL URL with a hostname.',
    );
  }

  const actualHostname = parsed.hostname.toLowerCase();
  if (actualHostname.includes('-pooler')) {
    throw new Error(
      'Pooled database endpoints are not allowed for validation.',
    );
  }
  if (actualHostname !== expectedHostname) {
    throw new Error(
      'Database hostname does not match BLASA_VALIDATION_DB_HOST.',
    );
  }

  // Connection-string SSL parameters can replace pg's explicit TLS options.
  // Remove them so certificate verification is controlled by the ssl object below.
  for (const option of [
    'sslmode',
    'sslrootcert',
    'sslcert',
    'sslkey',
    'sslpassword',
    'sslaccept',
  ]) {
    parsed.searchParams.delete(option);
  }

  return {
    connectionString: parsed.toString(),
    ssl: { rejectUnauthorized: true },
    connectionTimeoutMillis: CONNECTION_TIMEOUT_MS,
    application_name: 'blasa-neon-readonly-validation',
  };
}

export async function runReadOnlyValidation(
  env: ValidationEnvironment,
  makeClient: (options: ClientOptions) => ValidationClient = (options) =>
    new Client(options),
): Promise<Record<string, unknown>> {
  const options = createValidationClientOptions(env);
  let client: ValidationClient | undefined;
  let transactionStarted = false;
  let stage: OperationStage = 'connect';
  const connectStartedAt = performance.now();
  let diagnostics: Record<string, unknown> | undefined;
  let failure: SafeFailureDetails | undefined;
  let cleanupFailure: SafeFailureDetails | undefined;

  try {
    client = makeClient(options);
    await client.connect();
    stage = 'begin-read-only';
    await client.query('BEGIN READ ONLY');
    transactionStarted = true;

    stage = 'database-identity';
    const identity = await client.query(
      'SELECT session_user::text AS session_user, ' +
        'current_user::text AS current_user, ' +
        'current_database() AS database_name, ' +
        "current_setting('transaction_read_only') AS transaction_read_only, " +
        "current_setting('search_path') AS search_path, " +
        'current_schemas(true)::text[] AS effective_schemas, ' +
        'version() AS server_version',
    );
    const identityRow = requireSingleRow(
      identity.rows,
      stage,
      'identity_row_count',
    );
    requirePreflightCondition(
      identityRow.session_user === EXPECTED_ROLE,
      stage,
      'session_user_mismatch',
    );
    requirePreflightCondition(
      identityRow.current_user === EXPECTED_ROLE,
      stage,
      'current_user_mismatch',
    );
    requirePreflightCondition(
      identityRow.database_name === EXPECTED_DATABASE,
      stage,
      'database_mismatch',
    );
    requirePreflightCondition(
      identityRow.transaction_read_only === 'on',
      stage,
      'transaction_not_read_only',
    );
    requirePreflightCondition(
      Array.isArray(identityRow.effective_schemas),
      stage,
      'effective_schemas_invalid',
    );

    stage = 'postgis-check';
    const postgis = await client.query(
      'SELECT PostGIS_Full_Version() AS postgis_full_version',
    );
    const postgisRow = requireSingleRow(postgis.rows, stage);
    requirePreflightCondition(
      typeof postgisRow.postgis_full_version === 'string' &&
        postgisRow.postgis_full_version.includes(EXPECTED_POSTGIS_VERSION),
      stage,
    );

    stage = 'postgis-resolution';
    const extension = await client.query(
      'SELECT e.extversion, n.nspname AS extension_schema, ' +
        'n.nspname = ANY(current_schemas(true)) AS extension_schema_resolved, ' +
        "has_schema_privilege(current_user, n.oid, 'USAGE') AS schema_usage " +
        'FROM pg_extension AS e ' +
        'JOIN pg_namespace AS n ON n.oid = e.extnamespace ' +
        "WHERE e.extname = 'postgis'",
    );
    const extensionRow = requireSingleRow(extension.rows, stage);
    requirePreflightCondition(
      extensionRow.extversion === EXPECTED_POSTGIS_VERSION &&
        extensionRow.extension_schema === EXPECTED_POSTGIS_SCHEMA &&
        extensionRow.extension_schema_resolved === true &&
        extensionRow.schema_usage === true &&
        Array.isArray(identityRow.effective_schemas) &&
        identityRow.effective_schemas.includes(extensionRow.extension_schema),
      stage,
    );

    const geometryType = await client.query(
      'SELECT type_namespace.nspname AS geometry_type_schema, ' +
        "(to_regtype('geometry')::oid = geometry_type.oid) IS TRUE " +
        'AS geometry_resolves_to_extension, ' +
        "has_type_privilege(current_user, geometry_type.oid, 'USAGE') AS geometry_type_usage " +
        'FROM pg_extension AS extension ' +
        'JOIN pg_namespace AS extension_namespace ' +
        'ON extension_namespace.oid = extension.extnamespace ' +
        'JOIN pg_type AS geometry_type ' +
        'ON geometry_type.typnamespace = extension_namespace.oid ' +
        "AND geometry_type.typname = 'geometry' " +
        'JOIN pg_namespace AS type_namespace ' +
        'ON type_namespace.oid = geometry_type.typnamespace ' +
        "WHERE extension.extname = 'postgis'",
    );
    const geometryTypeRow = requireSingleRow(geometryType.rows, stage);
    requirePreflightCondition(
      geometryTypeRow.geometry_type_schema === EXPECTED_POSTGIS_SCHEMA &&
        geometryTypeRow.geometry_resolves_to_extension === true &&
        geometryTypeRow.geometry_type_usage === true,
      stage,
    );

    const postgisFunctions = await client.query(
      'WITH postgis_namespace AS (' +
        'SELECT namespace.oid, namespace.nspname ' +
        'FROM pg_extension AS extension ' +
        'JOIN pg_namespace AS namespace ON namespace.oid = extension.extnamespace ' +
        "WHERE extension.extname = 'postgis'" +
        '), required_functions(signature, routine_name, argument_count) AS (VALUES ' +
        "('st_geometrytype(geometry)', 'st_geometrytype', 1), " +
        "('st_srid(geometry)', 'st_srid', 1), " +
        "('st_isempty(geometry)', 'st_isempty', 1), " +
        "('st_isvalid(geometry)', 'st_isvalid', 1), " +
        "('st_equals(geometry,geometry)', 'st_equals', 2), " +
        "('st_multi(geometry)', 'st_multi', 1), " +
        "('postgis_full_version()', 'postgis_full_version', 0)), " +
        'resolved AS (' +
        'SELECT required.signature, required.routine_name, namespace.oid AS namespace_oid, ' +
        'to_regprocedure(required.signature) AS unqualified_oid, ' +
        'to_regprocedure(CASE required.argument_count ' +
        "WHEN 0 THEN format('%I.%I()', namespace.nspname, required.routine_name) " +
        "WHEN 1 THEN format('%I.%I(%I.%I)', namespace.nspname, required.routine_name, namespace.nspname, 'geometry') " +
        "WHEN 2 THEN format('%I.%I(%I.%I,%I.%I)', namespace.nspname, required.routine_name, namespace.nspname, 'geometry', namespace.nspname, 'geometry') " +
        'END) AS qualified_oid ' +
        'FROM postgis_namespace AS namespace CROSS JOIN required_functions AS required' +
        ') ' +
        'SELECT resolved.signature, ' +
        '(resolved.qualified_oid IS NOT NULL AND proc.oid IS NOT NULL ' +
        'AND proc.pronamespace = resolved.namespace_oid) AS resolves_in_extension_schema, ' +
        '(resolved.unqualified_oid = resolved.qualified_oid) IS TRUE AS unqualified_resolution_matches, ' +
        'CASE WHEN resolved.qualified_oid IS NULL THEN false ' +
        "ELSE has_function_privilege(current_user, resolved.qualified_oid, 'EXECUTE') " +
        'END AS can_execute ' +
        'FROM resolved LEFT JOIN pg_proc AS proc ON proc.oid = resolved.qualified_oid ' +
        'ORDER BY resolved.signature',
    );
    const expectedFunctionSignatures = new Set([
      'st_geometrytype(geometry)',
      'st_srid(geometry)',
      'st_isempty(geometry)',
      'st_isvalid(geometry)',
      'st_equals(geometry,geometry)',
      'st_multi(geometry)',
      'postgis_full_version()',
    ]);
    requirePreflightCondition(
      postgisFunctions.rows.length === expectedFunctionSignatures.size &&
        new Set(postgisFunctions.rows.map((row) => row.signature)).size ===
          expectedFunctionSignatures.size &&
        postgisFunctions.rows.every(
          (row) =>
            typeof row.signature === 'string' &&
            expectedFunctionSignatures.has(row.signature) &&
            row.resolves_in_extension_schema === true &&
            row.unqualified_resolution_matches === true &&
            row.can_execute === true,
        ),
      stage,
    );

    stage = 'privilege-check';
    const privileges = await client.query(
      'SELECT has_database_privilege(current_user, current_database(), ' +
        "'CONNECT') AS can_connect, " +
        'has_database_privilege(current_user, current_database(), ' +
        "'CREATE') AS can_create_schema, " +
        "has_language_privilege(current_user, 'plpgsql', 'USAGE') AS can_use_plpgsql",
    );
    const privilegeRow = requireSingleRow(privileges.rows, stage);
    requirePreflightCondition(
      privilegeRow.can_connect === true &&
        privilegeRow.can_create_schema === true &&
        privilegeRow.can_use_plpgsql === true,
      stage,
    );

    stage = 'schema-check';
    const schema = await client.query(
      "SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = 'blasa_gis') " +
        'AS blasa_gis_schema_exists',
    );
    const schemaRow = requireSingleRow(schema.rows, stage);
    requirePreflightCondition(
      schemaRow.blasa_gis_schema_exists === false,
      stage,
    );

    stage = 'table-check';
    const tables = await client.query(
      'SELECT expected.table_name, EXISTS (' +
        'SELECT 1 FROM pg_class AS relation ' +
        'JOIN pg_namespace AS namespace ON namespace.oid = relation.relnamespace ' +
        "WHERE namespace.nspname = 'blasa_gis' " +
        'AND relation.relname = expected.table_name' +
        ') AS exists ' +
        "FROM (VALUES ('source_snapshot'), ('osm_feature'), ('boundary_candidate')) " +
        'AS expected(table_name) ORDER BY expected.table_name',
    );
    const actualTableNames = tables.rows.map((row) => row.table_name).sort();
    requirePreflightCondition(
      tables.rows.length === EXPECTED_TABLES.length &&
        actualTableNames.every(
          (tableName, index) => tableName === EXPECTED_TABLES[index],
        ) &&
        tables.rows.every((row) => row.exists === false),
      stage,
    );

    diagnostics = {
      status: PREFLIGHT_SUCCESS_STATUS,
      sessionUser: identityRow.session_user,
      currentUser: identityRow.current_user,
      database: identityRow.database_name,
      transactionReadOnly: identityRow.transaction_read_only,
      searchPath: identityRow.search_path,
      effectiveSchemas: identityRow.effective_schemas,
      serverVersion: identityRow.server_version,
      postgisVersion: postgisRow.postgis_full_version,
      postgisExtensionVersion: extensionRow.extversion,
      postgisExtensionSchema: extensionRow.extension_schema,
      schemaExists: schemaRow.blasa_gis_schema_exists,
      tables: Object.fromEntries(
        tables.rows.map((row) => [String(row.table_name), Boolean(row.exists)]),
      ),
    };
  } catch (error) {
    const code =
      error &&
      typeof error === 'object' &&
      'code' in error &&
      typeof error.code === 'string'
        ? error.code
        : undefined;
    const timeoutReached =
      stage === 'connect' &&
      (code === 'ETIMEDOUT' ||
        performance.now() - connectStartedAt >= CONNECTION_TIMEOUT_MS);
    if (error instanceof SafeValidationError) {
      failure = error.details;
    } else {
      const classified = classifySafeFailure(error, stage, timeoutReached);
      failure =
        stage === 'database-identity'
          ? { ...classified, reason: 'identity_query_error' }
          : classified;
    }
  } finally {
    if (client && transactionStarted) {
      try {
        await client.query('ROLLBACK');
      } catch (error) {
        // Do not expose driver details; closing the client remains mandatory.
        cleanupFailure = classifySafeFailure(error, 'rollback');
      }
    }
    if (client) {
      try {
        await client.end();
      } catch (error) {
        // Do not expose arbitrary driver details during cleanup.
        cleanupFailure ??= classifySafeFailure(error, 'client-close');
      }
    }
  }

  if (failure) throw new SafeValidationError(failure);
  if (cleanupFailure) throw new SafeValidationError(cleanupFailure);
  return diagnostics ?? {};
}

async function main(): Promise<void> {
  try {
    const diagnostics = await runReadOnlyValidation(process.env);
    console.log(JSON.stringify(diagnostics, null, 2));
  } catch (error) {
    if (error instanceof SafeValidationError) {
      console.error(JSON.stringify({ status: 'failed', ...error.details }));
    } else {
      console.error(JSON.stringify({ status: 'failed', category: 'unknown' }));
    }
    process.exitCode = 1;
  }
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  void main();
}
