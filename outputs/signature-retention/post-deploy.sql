SELECT count(*) AS signatures FROM "Signatures";
SELECT tgname, tgenabled FROM pg_trigger
WHERE tgrelid = '"Signatures"'::regclass AND NOT tgisinternal ORDER BY tgname;
SELECT column_name, data_type FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = 'DocumentPurgeRecords' AND column_name = 'RetainedSignedFilesJson';
SELECT "MigrationId" FROM "__EFMigrationsHistory"
WHERE "MigrationId" IN ('20261214090000_RetainSignedFilesOnPurge','20261214090001_ImmutableSignatureEvidence') ORDER BY "MigrationId";
