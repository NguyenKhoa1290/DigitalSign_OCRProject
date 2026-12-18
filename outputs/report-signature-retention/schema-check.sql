COPY (SELECT table_name,column_name,data_type,is_nullable,column_default FROM information_schema.columns
WHERE table_schema='public' AND table_name <> '__EFMigrationsHistory' ORDER BY table_name,ordinal_position) TO STDOUT WITH CSV HEADER;
