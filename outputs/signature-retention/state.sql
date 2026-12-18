SELECT count(*) AS signatures FROM "Signatures";
SELECT count(*) AS active_ocr_jobs FROM "OcrJobs" WHERE "Status" IN ('Queued','Running');
SELECT count(*) AS pending_cleanup FROM "DocumentPurgeRecords" WHERE "FilesCleanedAt" IS NULL;
