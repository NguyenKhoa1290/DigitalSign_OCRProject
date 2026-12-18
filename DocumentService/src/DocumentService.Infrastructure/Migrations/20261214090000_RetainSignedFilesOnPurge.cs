using DocumentService.Infrastructure.Data;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

namespace DocumentService.Infrastructure.Migrations;

[DbContext(typeof(AppDbContext))]
[Migration("20261214090000_RetainSignedFilesOnPurge")]
public class RetainSignedFilesOnPurge : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.AddColumn<string>(
            name: "RetainedSignedFilesJson", table: "DocumentPurgeRecords", type: "jsonb", nullable: false, defaultValue: "[]");
        // Old purge jobs may have already removed their signature rows. Avoid deleting
        // any remaining evidence when those cleanup jobs resume after this upgrade.
        migrationBuilder.Sql("""
            UPDATE "DocumentPurgeRecords" SET "RetainedSignedFilesJson" = "ObjectNamesJson"
            WHERE "FilesCleanedAt" IS NULL;
            """);
    }

    protected override void Down(MigrationBuilder migrationBuilder) => migrationBuilder.DropColumn(
        name: "RetainedSignedFilesJson", table: "DocumentPurgeRecords");
}
