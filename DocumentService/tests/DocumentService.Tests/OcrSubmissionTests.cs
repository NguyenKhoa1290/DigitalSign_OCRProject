using DocumentService.API.Services;
using DocumentService.Core.Entities;
using DocumentService.Core.Exceptions;
using DocumentService.Infrastructure.Data;
using DocumentService.Infrastructure.Repositories;
using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace DocumentService.Tests;

public class OcrSubmissionTests
{
    private sealed class Fixture : IAsyncDisposable
    {
        public string Schema = "ocr_submit_" + Guid.NewGuid().ToString("N");
        public Guid Id = Guid.NewGuid(), Actor = Guid.NewGuid(), Version = Guid.NewGuid();
        public NpgsqlDataSource Source = null!;
        public OcrJobStore Store = null!;
        public AppDbContext Context() => new(new DbContextOptionsBuilder<AppDbContext>().UseNpgsql(Source).Options);
        public async Task Sql(string sql) { await using var c = Source.CreateCommand(sql); await c.ExecuteNonQueryAsync(); }
        public static async Task<Fixture> Create(bool incoming)
        {
            var config = new NpgsqlConnectionStringBuilder(Environment.GetEnvironmentVariable("HAU_OCR_JOB_TEST_POSTGRES"));
            if (config.Database != "fixture" || config.Host is not ("localhost" or "127.0.0.1"))
                throw new InvalidOperationException("Use an isolated local fixture database.");
            var f = new Fixture();
            await using (var c = new NpgsqlConnection(config.ConnectionString))
            { await c.OpenAsync(); await using var cmd = new NpgsqlCommand($"CREATE SCHEMA \"{f.Schema}\"", c); await cmd.ExecuteNonQueryAsync(); }
            config.SearchPath = f.Schema; f.Source = NpgsqlDataSource.Create(config.ConnectionString);
            await using var db = f.Context();
            await f.Sql(db.Database.GenerateCreateScript());
            await f.Sql("""
                CREATE TABLE "AppUsers" ("Id" uuid PRIMARY KEY,"IsActive" boolean NOT NULL,"FullName" text);
                CREATE TABLE "AppRoles" ("Id" uuid PRIMARY KEY,"RoleName" text NOT NULL);
                CREATE TABLE "AppUserRoles" ("UserId" uuid,"RoleId" uuid);
                CREATE TABLE "Signatures" ("DocId" uuid NOT NULL,"SignerId" uuid);
                """);
            await using (var cmd = f.Source.CreateCommand("""
                INSERT INTO "AppUsers" VALUES (@actor,true,'Operator');
                INSERT INTO "AppRoles" VALUES (@actor,'Admin');
                INSERT INTO "AppUserRoles" VALUES (@actor,@actor);
                """)) { cmd.Parameters.AddWithValue("actor", f.Actor); await cmd.ExecuteNonQueryAsync(); }
            db.Documents.Add(new Document { Id = f.Id, Title = "OCR submit fixture", CreatedById = f.Actor,
                DocTypeId = Guid.Parse(incoming ? "aaaaaaaa-0000-0000-0000-000000000001" : "aaaaaaaa-0000-0000-0000-000000000002"),
                MinioPath = "documents/source.pdf", FileName = "source.pdf", Status = "Draft", ConcurrencyVersion = f.Version });
            await db.SaveChangesAsync();
            f.Store = new(f.Source); await f.Store.InitializeAsync(); return f;
        }
        public Task<OcrJobDto> Enqueue() => Store.EnqueueAsync(Id, Actor, new(Version,"gemini-fixture","1"),default);
        public async Task Submit(bool incoming)
        {
            await using var db = Context(); var repo = new DocumentRepository(db);
            if (incoming) await repo.SubmitIncomingAsync(Id,Actor,Version,null);
            else { var doc = (await repo.GetByIdAsync(Id))!; doc.Status = "PendingDeptReview"; await repo.UpdateAsync(doc); }
        }
        public async ValueTask DisposeAsync()
        { await Sql($"DROP SCHEMA \"{Schema}\" CASCADE"); await Source.DisposeAsync(); }
    }

    [PostgresTheory]
    [InlineData(false,"Queued")][InlineData(false,"Running")]
    [InlineData(true,"Queued")][InlineData(true,"Running")]
    public async Task ActiveOcrBlocksSubmissionWithoutChangingDocumentOrJob(bool incoming,string state)
    {
        await using var f = await Fixture.Create(incoming); var job = await f.Enqueue();
        if (state == "Running") { await using var c = await f.Store.OpenAsync(default); await f.Store.ClaimAsync(c,job.Id,default); }
        var error = await Assert.ThrowsAsync<DocumentConflictException>(() => f.Submit(incoming)); Assert.Contains("OCR",error.Message);
        await using var db = f.Context(); var doc = await db.Documents.SingleAsync();
        Assert.Equal("Draft",doc.Status); Assert.Equal(f.Version,doc.ConcurrencyVersion);
        Assert.Null(doc.OfficiallyReceivedAt); Assert.Equal(0,await db.DocumentProcesses.CountAsync());
        Assert.Equal(state,(await f.Store.LatestAsync(f.Id,default))!.Status);
    }

    [PostgresTheory]
    [InlineData(false,"Succeeded")][InlineData(false,"Failed")]
    [InlineData(true,"Succeeded")][InlineData(true,"Failed")]
    public async Task TerminalOcrAllowsSubmission(bool incoming,string state)
    {
        await using var f = await Fixture.Create(incoming); await f.Enqueue();
        await f.Sql($"UPDATE \"OcrJobs\" SET \"Status\"='{state}',\"CompletedAt\"=now()");
        await f.Submit(incoming); await using var db = f.Context();
        Assert.Equal(incoming ? "PendingDirection" : "PendingDeptReview",(await db.Documents.SingleAsync()).Status);
        await Assert.ThrowsAsync<UnauthorizedDocumentAccessException>(() => f.Enqueue());
    }

    [PostgresTheory]
    [InlineData(false)][InlineData(true)]
    public async Task ConcurrentSubmissionAndEnqueueCannotBothSucceed(bool incoming)
    {
        await using var f = await Fixture.Create(incoming);
        async Task<bool> Try(Func<Task> call) { try { await call(); return true; } catch (DocumentServiceException) { return false; } }
        var results = await Task.WhenAll(Try(async () => { await f.Enqueue(); }), Try(() => f.Submit(incoming)));
        Assert.Single(results, x => x);
        await using var db = f.Context(); var status = (await db.Documents.SingleAsync()).Status;
        var job = await f.Store.LatestAsync(f.Id,default);
        Assert.True(status == "Draft" ? job?.Status == "Queued" : job == null);
    }
}
