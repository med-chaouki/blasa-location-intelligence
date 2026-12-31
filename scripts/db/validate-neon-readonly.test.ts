import assert from 'node:assert/strict';
import test from 'node:test';
import { types as pgTypes } from 'pg';
import {
  classifySafeFailure,
  createValidationClientOptions,
  PREFLIGHT_SUCCESS_STATUS,
  runReadOnlyValidation,
  SafeValidationError,
  type OperationStage,
} from './validate-neon-readonly.ts';

const directHost = 'validation.example.test';
const directUrl = `postgresql://tester:unit-test-password@${directHost}/neondb?sslmode=require`;
const expectedRole = 'blasa_phase2632_migrator';
const expectedFunctions = [
  'st_geometrytype(geometry)',
  'st_srid(geometry)',
  'st_isempty(geometry)',
  'st_isvalid(geometry)',
  'st_equals(geometry,geometry)',
  'st_multi(geometry)',
  'postgis_full_version()',
];
const getTextParserByOid = pgTypes.getTypeParser as unknown as (
  oid: number,
  format: 'text',
) => (value: string) => unknown;

type MockKind =
  | 'identity'
  | 'postgis'
  | 'extension'
  | 'geometry'
  | 'functions'
  | 'privileges'
  | 'schema'
  | 'tables';
type MockRows = Partial<Record<MockKind, Record<string, unknown>[]>>;

function healthyRows(): Record<MockKind, Record<string, unknown>[]> {
  return {
    identity: [
      {
        session_user: expectedRole,
        current_user: expectedRole,
        database_name: 'neondb',
        transaction_read_only: 'on',
        search_path: '"$user", public',
        effective_schemas: ['pg_catalog', 'public'],
        server_version: 'PostgreSQL 18.7 test version',
      },
    ],
    postgis: [{ postgis_full_version: 'POSTGIS="3.6.4" test version' }],
    extension: [
      {
        extversion: '3.6.4',
        extension_schema: 'public',
        extension_schema_resolved: true,
        schema_usage: true,
      },
    ],
    geometry: [
      {
        geometry_type_schema: 'public',
        geometry_resolves_to_extension: true,
        geometry_type_usage: true,
      },
    ],
    functions: [...expectedFunctions].sort().map((signature) => ({
      signature,
      resolves_in_extension_schema: true,
      unqualified_resolution_matches: true,
      can_execute: true,
    })),
    privileges: [
      { can_connect: true, can_create_schema: true, can_use_plpgsql: true },
    ],
    schema: [{ blasa_gis_schema_exists: false }],
    tables: [
      { table_name: 'boundary_candidate', exists: false },
      { table_name: 'osm_feature', exists: false },
      { table_name: 'source_snapshot', exists: false },
    ],
  };
}

function queryKind(query: string): MockKind | undefined {
  if (query.startsWith('SELECT session_user')) return 'identity';
  if (query.includes('PostGIS_Full_Version()')) return 'postgis';
  if (query.includes('WITH postgis_namespace')) return 'functions';
  if (query.includes("to_regtype('geometry')")) return 'geometry';
  if (
    query.includes('FROM pg_extension AS e') ||
    query.includes('FROM pg_extension AS extension')
  ) {
    return 'extension';
  }
  if (query.includes('has_database_privilege')) return 'privileges';
  if (query.includes('AS expected(table_name)')) return 'tables';
  if (query.includes("nspname = 'blasa_gis'")) return 'schema';
  return undefined;
}

function makeMockClient(
  overrides: MockRows = {},
  statements: string[] = [],
  onEnd: () => void = () => {},
) {
  const rows = { ...healthyRows(), ...overrides };
  return {
    async connect() {},
    async query(query: string) {
      statements.push(query);
      if (query === 'BEGIN READ ONLY' || query === 'ROLLBACK') {
        return { rows: [] };
      }
      const kind = queryKind(query);
      return { rows: kind ? (rows[kind] ?? []) : [] };
    },
    async end() {
      onEnd();
    },
  };
}

async function expectPreflightFailure(
  overrides: MockRows,
  expectedStage: OperationStage,
  expectedReason?: string,
): Promise<void> {
  await assert.rejects(
    runReadOnlyValidation(
      {
        DATABASE_URL_UNPOOLED: directUrl,
        BLASA_VALIDATION_DB_HOST: directHost,
      },
      () => makeMockClient(overrides),
    ),
    (error: Error) => {
      assert.ok(error instanceof SafeValidationError);
      assert.equal(error.details.stage, expectedStage);
      if (expectedReason) assert.equal(error.details.reason, expectedReason);
      assert.doesNotMatch(
        error.message,
        /unit-test-password|validation\.example\.test/,
      );
      return true;
    },
  );
}

test('rejects missing DATABASE_URL_UNPOOLED without falling back to DATABASE_URL', () => {
  assert.throws(
    () =>
      createValidationClientOptions({
        DATABASE_URL: 'postgresql://user:secret@production.example.test/neondb',
        BLASA_VALIDATION_DB_HOST: directHost,
      }),
    (error: Error) => {
      assert.match(error.message, /DATABASE_URL_UNPOOLED is required/);
      assert.doesNotMatch(error.message, /secret|production\.example\.test/);
      return true;
    },
  );
});

test('rejects a missing expected validation hostname', () => {
  assert.throws(
    () => createValidationClientOptions({ DATABASE_URL_UNPOOLED: directUrl }),
    (error: Error) => {
      assert.match(
        error.message,
        /BLASA_VALIDATION_DB_HOST must be configured/,
      );
      assert.doesNotMatch(
        error.message,
        /unit-test-password|validation\.example\.test/,
      );
      return true;
    },
  );
});

test('rejects a production hostname that differs from the expected validation hostname', () => {
  const productionUrl =
    'postgresql://user:unit-test-password@production.example.test/neondb';
  assert.throws(
    () =>
      createValidationClientOptions({
        DATABASE_URL_UNPOOLED: productionUrl,
        BLASA_VALIDATION_DB_HOST: directHost,
      }),
    (error: Error) => {
      assert.match(error.message, /does not match BLASA_VALIDATION_DB_HOST/);
      assert.doesNotMatch(
        error.message,
        /unit-test-password|production\.example\.test/,
      );
      return true;
    },
  );
});

test('rejects a pooled hostname', () => {
  assert.throws(
    () =>
      createValidationClientOptions({
        DATABASE_URL_UNPOOLED:
          'postgresql://user:unit-test-password@validation-pooler.example.test/neondb',
        BLASA_VALIDATION_DB_HOST: directHost,
      }),
    /Pooled database endpoints are not allowed/,
  );
});

test('accepts only the exact configured direct validation hostname with verified TLS and bounded timeout', () => {
  const options = createValidationClientOptions({
    DATABASE_URL_UNPOOLED: directUrl,
    BLASA_VALIDATION_DB_HOST: directHost,
  });

  assert.equal(new URL(options.connectionString).hostname, directHost);
  assert.deepEqual(options.ssl, { rejectUnauthorized: true });
  assert.equal(options.connectionTimeoutMillis, 30_000);
});

test('error messages do not include connection strings or passwords', () => {
  const connectionString =
    'postgresql://secret-user:very-secret-password@production.example.test/neondb';
  assert.throws(
    () =>
      createValidationClientOptions({
        DATABASE_URL_UNPOOLED: connectionString,
        BLASA_VALIDATION_DB_HOST: directHost,
      }),
    (error: Error) => {
      assert.doesNotMatch(
        error.message,
        /secret-user|very-secret-password|production\.example\.test/,
      );
      assert.doesNotMatch(error.message, /postgresql:\/\//);
      return true;
    },
  );
});

test('passes only after every read-only identity, PostGIS, privilege, and absence check succeeds', async () => {
  const statements: string[] = [];
  let closed = false;
  const result = await runReadOnlyValidation(
    {
      DATABASE_URL_UNPOOLED: directUrl,
      BLASA_VALIDATION_DB_HOST: directHost,
    },
    () => makeMockClient({}, statements, () => (closed = true)),
  );

  assert.equal(statements[0], 'BEGIN READ ONLY');
  assert.equal(statements.at(-1), 'ROLLBACK');
  assert.ok(
    statements
      .slice(1, -1)
      .every((statement) => /^SELECT\b|^WITH\b/.test(statement)),
  );
  assert.ok(
    statements.some((statement) =>
      statement.includes('st_geometrytype(geometry)'),
    ),
  );
  assert.ok(
    statements.some((statement) => statement.includes('st_srid(geometry)')),
  );
  assert.ok(
    statements.some((statement) => statement.includes('st_isempty(geometry)')),
  );
  assert.ok(
    statements.some((statement) => statement.includes('st_isvalid(geometry)')),
  );
  assert.ok(
    statements.some((statement) =>
      statement.includes('st_equals(geometry,geometry)'),
    ),
  );
  assert.ok(
    statements.some((statement) => statement.includes('st_multi(geometry)')),
  );
  assert.ok(
    statements.some((statement) =>
      statement.includes("to_regtype('geometry')"),
    ),
  );
  assert.equal(closed, true);
  assert.equal(result.sessionUser, expectedRole);
  assert.equal(result.currentUser, expectedRole);
  assert.equal(
    result.status,
    'PREFLIGHT PASSED — AWAITING EXPLICIT MIGRATION APPROVAL',
  );
  assert.equal(result.status, PREFLIGHT_SUCCESS_STATUS);
  assert.equal(result.database, 'neondb');
  assert.equal(result.transactionReadOnly, 'on');
  assert.equal(result.postgisExtensionVersion, '3.6.4');
  assert.equal(result.schemaExists, false);
  assert.deepEqual(result.tables, {
    boundary_candidate: false,
    osm_feature: false,
    source_snapshot: false,
  });
});

test('casts current_schemas name[] to text[] for node-postgres array parsing', async () => {
  const nameArrayValue = getTextParserByOid(
    1003,
    'text',
  )('{pg_catalog,public}');
  const textArrayValue = getTextParserByOid(
    1009,
    'text',
  )('{pg_catalog,public}');
  assert.equal(typeof nameArrayValue, 'string');
  assert.deepEqual(textArrayValue, ['pg_catalog', 'public']);

  const statements: string[] = [];
  await runReadOnlyValidation(
    {
      DATABASE_URL_UNPOOLED: directUrl,
      BLASA_VALIDATION_DB_HOST: directHost,
    },
    () => makeMockClient({}, statements),
  );
  assert.ok(
    statements.some((statement) =>
      statement.includes('current_schemas(true)::text[] AS effective_schemas'),
    ),
  );
});

test('rejects session role, database, and transaction identity mismatches', async () => {
  await expectPreflightFailure(
    {
      identity: [{ ...healthyRows().identity[0], session_user: 'other_role' }],
    },
    'database-identity',
    'session_user_mismatch',
  );
  await expectPreflightFailure(
    {
      identity: [{ ...healthyRows().identity[0], current_user: 'other_role' }],
    },
    'database-identity',
    'current_user_mismatch',
  );
  await expectPreflightFailure(
    { identity: [{ ...healthyRows().identity[0], database_name: 'otherdb' }] },
    'database-identity',
    'database_mismatch',
  );
  await expectPreflightFailure(
    {
      identity: [
        { ...healthyRows().identity[0], transaction_read_only: 'off' },
      ],
    },
    'database-identity',
    'transaction_not_read_only',
  );
});

test('fails closed with safe reasons for zero or multiple identity rows', async () => {
  await expectPreflightFailure(
    { identity: [] },
    'database-identity',
    'identity_row_count',
  );
  await expectPreflightFailure(
    { identity: [healthyRows().identity[0], healthyRows().identity[0]] },
    'database-identity',
    'identity_row_count',
  );
});

test('fails closed for missing or null identity fields with fixed reasons', async () => {
  await expectPreflightFailure(
    { identity: [{ ...healthyRows().identity[0], session_user: null }] },
    'database-identity',
    'session_user_mismatch',
  );
  await expectPreflightFailure(
    { identity: [{ ...healthyRows().identity[0], current_user: null }] },
    'database-identity',
    'current_user_mismatch',
  );
  await expectPreflightFailure(
    { identity: [{ ...healthyRows().identity[0], database_name: null }] },
    'database-identity',
    'database_mismatch',
  );
  await expectPreflightFailure(
    {
      identity: [{ ...healthyRows().identity[0], transaction_read_only: null }],
    },
    'database-identity',
    'transaction_not_read_only',
  );
  await expectPreflightFailure(
    { identity: [{ ...healthyRows().identity[0], effective_schemas: null }] },
    'database-identity',
    'effective_schemas_invalid',
  );
  await expectPreflightFailure(
    {
      identity: [{ ...healthyRows().identity[0], effective_schemas: 'public' }],
    },
    'database-identity',
    'effective_schemas_invalid',
  );
});

test('reports only recognized SQLSTATE or a fixed category for identity query errors', async () => {
  for (const sample of [
    {
      error: Object.assign(new Error('private SQL message with password'), {
        code: '42703',
      }),
      expectedCategory: 'PostgreSQL query error',
      expectedCode: '42703',
    },
    {
      error: Object.assign(
        new Error('private runtime error and connection URL'),
        {
          code: 'not-a-safe-code',
        },
      ),
      expectedCategory: 'unknown',
      expectedCode: undefined,
    },
  ]) {
    await assert.rejects(
      runReadOnlyValidation(
        {
          DATABASE_URL_UNPOOLED: directUrl,
          BLASA_VALIDATION_DB_HOST: directHost,
        },
        () => {
          const healthy = makeMockClient();
          return {
            ...healthy,
            async query(query: string) {
              if (query.startsWith('SELECT session_user')) {
                throw sample.error;
              }
              return healthy.query(query);
            },
          };
        },
      ),
      (error: Error) => {
        assert.ok(error instanceof SafeValidationError);
        assert.equal(error.details.stage, 'database-identity');
        assert.equal(error.details.reason, 'identity_query_error');
        assert.equal(error.details.category, sample.expectedCategory);
        assert.equal(error.details.code, sample.expectedCode);
        assert.doesNotMatch(
          error.message,
          /private SQL message|private runtime error|password|connection URL/,
        );
        assert.doesNotMatch(
          JSON.stringify(error.details),
          /private SQL message|private runtime error|password|connection URL|not-a-safe-code/,
        );
        return true;
      },
    );
  }
});

test('rejects a missing or unexpected PostGIS full-version result', async () => {
  await expectPreflightFailure({ postgis: [] }, 'postgis-check');
  await expectPreflightFailure(
    { postgis: [{ postgis_full_version: 'POSTGIS="3.6.3"' }] },
    'postgis-check',
  );
});

test('rejects absent, unexpected-version, unresolved, or unusable PostGIS extension metadata', async () => {
  await expectPreflightFailure({ extension: [] }, 'postgis-resolution');
  await expectPreflightFailure(
    { extension: [{ ...healthyRows().extension[0], extversion: '3.6.3' }] },
    'postgis-resolution',
  );
  await expectPreflightFailure(
    {
      extension: [
        { ...healthyRows().extension[0], extension_schema_resolved: false },
      ],
    },
    'postgis-resolution',
  );
  await expectPreflightFailure(
    {
      extension: [
        {
          ...healthyRows().extension[0],
          extension_schema: 'unexpected_schema',
        },
      ],
    },
    'postgis-resolution',
  );
  await expectPreflightFailure(
    {
      extension: [{ ...healthyRows().extension[0], extension_schema: null }],
    },
    'postgis-resolution',
  );
  await expectPreflightFailure(
    { extension: [{ ...healthyRows().extension[0], schema_usage: false }] },
    'postgis-resolution',
  );
  await expectPreflightFailure(
    {
      identity: [
        {
          ...healthyRows().identity[0],
          effective_schemas: ['pg_catalog', 'different_schema'],
        },
      ],
    },
    'postgis-resolution',
  );
});

test('rejects a missing or unusable geometry type', async () => {
  await expectPreflightFailure(
    {
      geometry: [
        {
          geometry_type_schema: 'public',
          geometry_resolves_to_extension: false,
          geometry_type_usage: false,
        },
      ],
    },
    'postgis-resolution',
  );
  await expectPreflightFailure(
    {
      geometry: [
        {
          geometry_type_schema: 'public',
          geometry_resolves_to_extension: true,
          geometry_type_usage: false,
        },
      ],
    },
    'postgis-resolution',
  );
  await expectPreflightFailure(
    {
      geometry: [
        {
          geometry_type_schema: 'other_schema',
          geometry_resolves_to_extension: false,
          geometry_type_usage: true,
        },
      ],
    },
    'postgis-resolution',
  );
  await expectPreflightFailure({ geometry: [] }, 'postgis-resolution');
  await expectPreflightFailure(
    {
      geometry: [
        {
          geometry_type_schema: null,
          geometry_resolves_to_extension: true,
          geometry_type_usage: true,
        },
      ],
    },
    'postgis-resolution',
  );
});

test('checks the complete migration PostGIS function inventory and fails for each unresolved or non-executable function', async () => {
  const healthyFunctionRows = healthyRows().functions;
  assert.deepEqual(
    healthyFunctionRows.map((row) => row.signature),
    [...expectedFunctions].sort(),
  );

  for (const signature of expectedFunctions) {
    await expectPreflightFailure(
      {
        functions: healthyFunctionRows.map((row) =>
          row.signature === signature
            ? { ...row, resolves_in_extension_schema: false }
            : row,
        ),
      },
      'postgis-resolution',
    );
    await expectPreflightFailure(
      {
        functions: healthyFunctionRows.map((row) =>
          row.signature === signature ? { ...row, can_execute: false } : row,
        ),
      },
      'postgis-resolution',
    );
  }

  await expectPreflightFailure(
    { functions: healthyFunctionRows.slice(1) },
    'postgis-resolution',
  );
  await expectPreflightFailure(
    {
      functions: [...healthyFunctionRows.slice(1), healthyFunctionRows[1]],
    },
    'postgis-resolution',
  );
  await expectPreflightFailure(
    {
      functions: healthyFunctionRows.map((row) =>
        row.signature === expectedFunctions[0]
          ? { ...row, unqualified_resolution_matches: false }
          : row,
      ),
    },
    'postgis-resolution',
  );
  await expectPreflightFailure(
    {
      functions: healthyFunctionRows.map((row) =>
        row.signature === expectedFunctions[0]
          ? { ...row, resolves_in_extension_schema: false }
          : row,
      ),
    },
    'postgis-resolution',
  );
});

test('rejects missing effective database and PL/pgSQL privileges', async () => {
  for (const privilege of [
    'can_connect',
    'can_create_schema',
    'can_use_plpgsql',
  ]) {
    await expectPreflightFailure(
      {
        privileges: [{ ...healthyRows().privileges[0], [privilege]: false }],
      },
      'privilege-check',
    );
  }
  await expectPreflightFailure({ privileges: [] }, 'privilege-check');
});

test('rejects an existing or uninspectable target schema', async () => {
  await expectPreflightFailure(
    { schema: [{ blasa_gis_schema_exists: true }] },
    'schema-check',
  );
  await expectPreflightFailure({ schema: [] }, 'schema-check');
});

test('rejects any existing, missing, or unexpected target table result', async () => {
  await expectPreflightFailure(
    {
      tables: healthyRows().tables.map((row) =>
        row.table_name === 'osm_feature' ? { ...row, exists: true } : row,
      ),
    },
    'table-check',
  );
  await expectPreflightFailure(
    { tables: healthyRows().tables.slice(1) },
    'table-check',
  );
  await expectPreflightFailure(
    {
      tables: [
        ...healthyRows().tables.slice(1),
        { table_name: 'unexpected_table', exists: false },
      ],
    },
    'table-check',
  );
});

const classificationCases: Array<{
  name: string;
  code?: string;
  stage: OperationStage;
  category: string;
  timeoutReached?: boolean;
}> = [
  {
    name: 'DNS resolution',
    code: 'ENOTFOUND',
    stage: 'connect',
    category: 'DNS resolution',
  },
  {
    name: 'connection refused',
    code: 'ECONNREFUSED',
    stage: 'connect',
    category: 'connection refused',
  },
  {
    name: 'connection timeout',
    code: 'ETIMEDOUT',
    stage: 'connect',
    category: 'connection timeout',
    timeoutReached: true,
  },
  {
    name: 'TLS/certificate',
    code: 'ERR_TLS_CERT_ALTNAME_INVALID',
    stage: 'connect',
    category: 'TLS/certificate',
  },
  {
    name: 'authentication',
    code: '28P01',
    stage: 'connect',
    category: 'authentication',
  },
  {
    name: 'authorization',
    code: '42501',
    stage: 'schema-check',
    category: 'authorization',
  },
  {
    name: 'PostgreSQL query error',
    code: '42P01',
    stage: 'table-check',
    category: 'PostgreSQL query error',
  },
];

for (const sample of classificationCases) {
  test(`classifies ${sample.name} using whitelisted details`, () => {
    const details = classifySafeFailure(
      Object.assign(new Error('private message must not be reported'), {
        code: sample.code,
      }),
      sample.stage,
    );
    assert.equal(details.category, sample.category);
    assert.equal(details.stage, sample.stage);
    assert.equal(details.code, sample.code);
    assert.equal(details.timeoutReached, sample.timeoutReached ?? false);
  });
}

test('unknown errors remain unknown and unsafe codes and syscalls are omitted', () => {
  const details = classifySafeFailure(
    Object.assign(new Error('password and hostname are private'), {
      code: 'private-password',
      syscall: 'private-hostname',
    }),
    'connect',
  );
  assert.deepEqual(details, {
    stage: 'connect',
    category: 'unknown',
    timeoutReached: false,
  });
});

test('reports operation stages safely and closes the client after failures', async () => {
  const stageCases: Array<{
    stage: OperationStage;
    kind?: MockKind;
    query?: string;
    rollbackExpected: boolean;
  }> = [
    { stage: 'connect', rollbackExpected: false },
    {
      stage: 'begin-read-only',
      query: 'BEGIN READ ONLY',
      rollbackExpected: false,
    },
    { stage: 'database-identity', kind: 'identity', rollbackExpected: true },
    { stage: 'postgis-check', kind: 'postgis', rollbackExpected: true },
    { stage: 'postgis-resolution', kind: 'extension', rollbackExpected: true },
    { stage: 'privilege-check', kind: 'privileges', rollbackExpected: true },
    { stage: 'schema-check', kind: 'schema', rollbackExpected: true },
    { stage: 'table-check', kind: 'tables', rollbackExpected: true },
  ];

  for (const sample of stageCases) {
    let closed = false;
    let rolledBack = false;
    const privateFailure = Object.assign(
      new Error('private connection detail'),
      { code: 'unlisted-private-code' },
    );
    await assert.rejects(
      runReadOnlyValidation(
        {
          DATABASE_URL_UNPOOLED: directUrl,
          BLASA_VALIDATION_DB_HOST: directHost,
        },
        () => {
          const healthy = makeMockClient({}, [], () => (closed = true));
          return {
            ...healthy,
            async connect() {
              if (sample.stage === 'connect') throw privateFailure;
            },
            async query(query: string) {
              if (query === 'ROLLBACK') {
                rolledBack = true;
                return { rows: [] };
              }
              if (
                (sample.stage === 'begin-read-only' &&
                  query === sample.query) ||
                (sample.kind !== undefined && queryKind(query) === sample.kind)
              ) {
                throw privateFailure;
              }
              return healthy.query(query);
            },
          };
        },
      ),
      (error: Error) => {
        assert.ok(error instanceof SafeValidationError);
        assert.equal(error.details.stage, sample.stage);
        assert.equal(error.details.category, 'unknown');
        assert.doesNotMatch(
          error.message,
          /private connection detail|private-password/,
        );
        assert.doesNotMatch(
          JSON.stringify(error.details),
          /private connection detail|unlisted-private-code/,
        );
        return true;
      },
    );
    assert.equal(closed, true);
    assert.equal(rolledBack, sample.rollbackExpected);
  }
});

test('cleanup failures reject preflight while still attempting rollback and client close', async () => {
  const cases = [
    { rollbackFails: true, closeFails: false, expectedStage: 'rollback' },
    { rollbackFails: false, closeFails: true, expectedStage: 'client-close' },
    { rollbackFails: true, closeFails: true, expectedStage: 'rollback' },
  ] as const;

  for (const sample of cases) {
    let rollbackAttempts = 0;
    let closeAttempts = 0;
    await assert.rejects(
      runReadOnlyValidation(
        {
          DATABASE_URL_UNPOOLED: directUrl,
          BLASA_VALIDATION_DB_HOST: directHost,
        },
        () => {
          const healthy = makeMockClient();
          return {
            ...healthy,
            async query(query: string) {
              if (query === 'ROLLBACK') {
                rollbackAttempts += 1;
                if (sample.rollbackFails) {
                  throw new Error('private rollback detail');
                }
                return { rows: [] };
              }
              return healthy.query(query);
            },
            async end() {
              closeAttempts += 1;
              if (sample.closeFails) {
                throw new Error('private client-close detail');
              }
            },
          };
        },
      ),
      (error: Error) => {
        assert.ok(error instanceof SafeValidationError);
        assert.equal(error.details.stage, sample.expectedStage);
        assert.equal(error.details.category, 'unknown');
        assert.doesNotMatch(
          error.message,
          /private rollback detail|private client-close detail/,
        );
        assert.doesNotMatch(
          JSON.stringify(error.details),
          /private rollback detail|private client-close detail/,
        );
        return true;
      },
    );
    assert.equal(rollbackAttempts, 1);
    assert.equal(closeAttempts, 1);
  }
});
