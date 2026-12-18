using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;
using SignService.Infrastructure.Data;

namespace SignService.Infrastructure.Migrations;

[DbContext(typeof(AppDbContext))]
[Migration("20261214090001_ImmutableSignatureEvidence")]
public class ImmutableSignatureEvidence : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder) => migrationBuilder.Sql("""
        CREATE FUNCTION hau_protect_signature_evidence() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION USING ERRCODE = '55000', MESSAGE = 'Signed evidence is immutable; revoke the certificate instead of deleting a signature.';
        END;
        $$;
        CREATE TRIGGER hau_signature_evidence_immutable
            BEFORE UPDATE OR DELETE ON "Signatures"
            FOR EACH ROW EXECUTE FUNCTION hau_protect_signature_evidence();
        CREATE TRIGGER hau_signature_evidence_no_truncate
            BEFORE TRUNCATE ON "Signatures"
            FOR EACH STATEMENT EXECUTE FUNCTION hau_protect_signature_evidence();
        """);

    protected override void Down(MigrationBuilder migrationBuilder) => migrationBuilder.Sql("""
        DROP TRIGGER IF EXISTS hau_signature_evidence_no_truncate ON "Signatures";
        DROP TRIGGER IF EXISTS hau_signature_evidence_immutable ON "Signatures";
        DROP FUNCTION IF EXISTS hau_protect_signature_evidence();
        """);
}
