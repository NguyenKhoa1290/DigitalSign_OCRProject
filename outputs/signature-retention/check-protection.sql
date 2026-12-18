SELECT count(*) AS signatures FROM "Signatures";
SELECT tgname, tgenabled FROM pg_trigger
WHERE tgrelid = '"Signatures"'::regclass AND NOT tgisinternal ORDER BY tgname;
SELECT "MigrationId" FROM "__EFMigrationsHistory" WHERE "MigrationId" LIKE '%ImmutableSignatureEvidence';
