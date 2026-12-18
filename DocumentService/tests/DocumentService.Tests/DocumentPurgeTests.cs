using DocumentService.Core.DTOs;
using DocumentService.Core.Entities;
using DocumentService.Core.Exceptions;
using DocumentService.Core.Interfaces;
using DocumentService.Infrastructure.Data;
using DocumentService.Infrastructure.Services;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using Moq;

namespace DocumentService.Tests;

public class DocumentPurgeTests
{
    private sealed class Fixture : IAsyncDisposable
    {
        public SqliteConnection Connection = new("Data Source=:memory:");
        public AppDbContext Db = null!;
        public Mock<IFileStorageService> Files = new();
        public DocumentActor Admin = new(Guid.NewGuid(), ["Admin"]);
        public DocumentPurgeService Service => new(Db, Files.Object, NullLogger<DocumentPurgeService>.Instance);
        public DocumentPurgeDto Request(Document doc) => new() { Reason = "Wrong record", ConfirmationTitle = doc.Title, ExpectedVersion = doc.ConcurrencyVersion };
        public async Task<Document> Seed(bool deleted = true)
        {
            await Connection.OpenAsync();
            Db = new(new DbContextOptionsBuilder<AppDbContext>().UseSqlite(Connection).Options);
            await Db.Database.EnsureCreatedAsync();
            await Db.Database.ExecuteSqlRawAsync("CREATE TABLE Signatures (DocId TEXT NOT NULL, SignerId TEXT NOT NULL DEFAULT '00000000-0000-0000-0000-000000000000', SignedAt TEXT NOT NULL DEFAULT '2026-01-01', SignatureType TEXT NOT NULL DEFAULT 'PersonalSignature', SignedFilePath TEXT NULL)");
            var doc = new Document { Id = Guid.NewGuid(), Title = "Purge fixture", IsDeleted = deleted, Status = "Published",
                DocTypeId = Guid.Parse("aaaaaaaa-0000-0000-0000-000000000002"), MinioPath = "documents/final.pdf",
                IncomingOriginalPath = "documents/original.pdf", IncomingDirectionPath = "documents/final.pdf", ConcurrencyVersion = Guid.Empty };
            Db.Add(doc);
            Db.Add(new DocumentProcess { Id = Guid.NewGuid(), DocId = doc.Id, Action = "Cancel", Timestamp = DateTime.UtcNow });
            await Db.SaveChangesAsync();
            await Db.Database.ExecuteSqlInterpolatedAsync($"INSERT INTO Signatures (DocId, SignedFilePath) VALUES ({doc.Id}, 'documents/final.pdf')");
            Db.ChangeTracker.Clear();
            Files.Setup(f => f.DeleteFileAsync(It.IsAny<string>(), "documents")).ReturnsAsync(true);
            return doc;
        }
        public async ValueTask DisposeAsync() { if (Db != null) await Db.DisposeAsync(); await Connection.DisposeAsync(); }
    }

    [Fact]
    public async Task PurgeDeletesWorkingRecord_ButRetainsSignatureAndSignedPdf_WithIdempotentRetry()
    {
        await using var f = new Fixture(); var doc = await f.Seed();
        var result = await f.Service.PurgeAsync(doc.Id, f.Admin, f.Request(doc));
        Assert.False(result.FilesPendingCleanup);
        Assert.Empty(await f.Db.Documents.IgnoreQueryFilters().ToListAsync());
        Assert.Empty(await f.Db.DocumentProcesses.ToListAsync());
        Assert.Single(await f.Db.SignatureEvidence.ToListAsync());
        var audit = await f.Db.DocumentPurgeRecords.SingleAsync();
        Assert.Equal(doc.Id, audit.DocId); Assert.Equal(f.Admin.UserId, audit.ActorId); Assert.Equal("Wrong record", audit.Reason);
        Assert.NotNull(audit.FilesCleanedAt);
        Assert.Contains("final.pdf", audit.RetainedSignedFilesJson);
        f.Files.Verify(s => s.DeleteFileAsync("final.pdf", "documents"), Times.Never);
        f.Files.Verify(s => s.DeleteFileAsync("original.pdf", "documents"), Times.Once);
        await f.Service.PurgeAsync(doc.Id, f.Admin, f.Request(doc));
        Assert.Single(await f.Db.DocumentPurgeRecords.ToListAsync());
        f.Files.Verify(s => s.DeleteFileAsync(It.IsAny<string>(), "documents"), Times.Once);
    }

    [Theory]
    [InlineData("Specialist")]
    [InlineData("Clerk")]
    [InlineData("Manager")]
    [InlineData("BoardOfDirectors")]
    public async Task NonAdminCannotPurge(string role)
    {
        await using var f = new Fixture(); var doc = await f.Seed();
        await Assert.ThrowsAsync<UnauthorizedDocumentAccessException>(() => f.Service.PurgeAsync(doc.Id, new(Guid.NewGuid(), [role]), f.Request(doc)));
        Assert.Single(await f.Db.Documents.IgnoreQueryFilters().ToListAsync());
        f.Files.Verify(s => s.DeleteFileAsync(It.IsAny<string>(), It.IsAny<string>()), Times.Never);
    }

    [Fact]
    public async Task ActiveDocumentCannotBePurged()
    {
        await using var f = new Fixture(); var doc = await f.Seed(false);
        await Assert.ThrowsAsync<DocumentConflictException>(() => f.Service.PurgeAsync(doc.Id, f.Admin, f.Request(doc)));
        Assert.Empty(await f.Db.DocumentPurgeRecords.ToListAsync());
    }

    [Fact]
    public async Task MissingVersionWrongTitleBlankReasonAndStaleVersionNeverDeleteFiles()
    {
        await using var f = new Fixture(); var doc = await f.Seed();
        var request = f.Request(doc); request.ExpectedVersion = null;
        await Assert.ThrowsAsync<DocumentServiceException>(() => f.Service.PurgeAsync(doc.Id, f.Admin, request));
        request = f.Request(doc); request.ConfirmationTitle = "Other title";
        await Assert.ThrowsAsync<DocumentServiceException>(() => f.Service.PurgeAsync(doc.Id, f.Admin, request));
        request = f.Request(doc); request.Reason = " ";
        await Assert.ThrowsAsync<DocumentServiceException>(() => f.Service.PurgeAsync(doc.Id, f.Admin, request));
        request = f.Request(doc); request.ExpectedVersion = Guid.NewGuid();
        await Assert.ThrowsAsync<DocumentConflictException>(() => f.Service.PurgeAsync(doc.Id, f.Admin, request));
        Assert.Single(await f.Db.Documents.IgnoreQueryFilters().ToListAsync());
        f.Files.Verify(s => s.DeleteFileAsync(It.IsAny<string>(), It.IsAny<string>()), Times.Never);
    }

    [Fact]
    public async Task UnavailableStorageQueuesCleanup_AndLaterRetries()
    {
        await using var f = new Fixture(); var doc = await f.Seed();
        f.Files.Setup(s => s.DeleteFileAsync(It.IsAny<string>(), "documents")).ReturnsAsync(false);
        Assert.True((await f.Service.PurgeAsync(doc.Id, f.Admin, f.Request(doc))).FilesPendingCleanup);
        Assert.Null((await f.Db.DocumentPurgeRecords.SingleAsync()).FilesCleanedAt);
        f.Files.Setup(s => s.DeleteFileAsync(It.IsAny<string>(), "documents")).ReturnsAsync(true);
        await f.Service.CleanupPendingAsync();
        Assert.NotNull((await f.Db.DocumentPurgeRecords.SingleAsync()).FilesCleanedAt);
    }

    [Fact]
    public async Task FilesReferencedByAnotherDocumentArePreserved()
    {
        await using var f = new Fixture(); var doc = await f.Seed();
        f.Db.Add(new Document { Id = Guid.NewGuid(), Title = "Shared file", MinioPath = "final.pdf", IsDeleted = true, DocTypeId = doc.DocTypeId });
        await f.Db.SaveChangesAsync(); f.Db.ChangeTracker.Clear();
        await f.Service.PurgeAsync(doc.Id, f.Admin, f.Request(doc));
        f.Files.Verify(s => s.DeleteFileAsync("final.pdf", "documents"), Times.Never);
        f.Files.Verify(s => s.DeleteFileAsync("original.pdf", "documents"), Times.Once);
    }

    [Fact]
    public async Task AllSignedRevisionsArePreserved_WhileUnsignedSourceIsCleaned()
    {
        await using var f = new Fixture(); var doc = await f.Seed();
        var tracked = await f.Db.Documents.IgnoreQueryFilters().SingleAsync();
        tracked.MinioPath = "documents/source.docx";
        tracked.SignedPdfPath = "documents/final.pdf";
        tracked.IncomingDirectionPath = "documents/direction.pdf";
        await f.Db.SaveChangesAsync(); f.Db.ChangeTracker.Clear();
        await f.Db.Database.ExecuteSqlInterpolatedAsync($"INSERT INTO Signatures (DocId, SignedFilePath) VALUES ({doc.Id}, 'documents/direction.pdf')");
        await f.Service.PurgeAsync(doc.Id, f.Admin, f.Request(doc));
        Assert.Equal(2, await f.Db.SignatureEvidence.CountAsync());
        f.Files.Verify(s => s.DeleteFileAsync("final.pdf", "documents"), Times.Never);
        f.Files.Verify(s => s.DeleteFileAsync("direction.pdf", "documents"), Times.Never);
        f.Files.Verify(s => s.DeleteFileAsync("source.docx", "documents"), Times.Once);
    }

    [Fact]
    public async Task LegacySignatureWithoutVersionPath_KeepsCurrentSource()
    {
        await using var f = new Fixture(); var doc = await f.Seed();
        await f.Db.Database.ExecuteSqlRawAsync("UPDATE Signatures SET SignedFilePath = NULL");
        var tracked = await f.Db.Documents.IgnoreQueryFilters().SingleAsync();
        tracked.IncomingDirectionPath = null;
        await f.Db.SaveChangesAsync(); f.Db.ChangeTracker.Clear();
        await f.Service.PurgeAsync(doc.Id, f.Admin, f.Request(doc));
        Assert.Single(await f.Db.SignatureEvidence.ToListAsync());
        f.Files.Verify(s => s.DeleteFileAsync("final.pdf", "documents"), Times.Never);
    }

    [Fact]
    public async Task RetainedVersionWithoutSignatureRow_RemainsProtectedDuringCleanupRetry()
    {
        await using var f = new Fixture(); var doc = await f.Seed();
        await f.Db.Database.ExecuteSqlRawAsync("DELETE FROM Signatures");
        f.Files.Setup(s => s.DeleteFileAsync("original.pdf", "documents")).ReturnsAsync(false);
        Assert.True((await f.Service.PurgeAsync(doc.Id, f.Admin, f.Request(doc))).FilesPendingCleanup);
        f.Files.Setup(s => s.DeleteFileAsync("original.pdf", "documents")).ReturnsAsync(true);
        await f.Service.CleanupPendingAsync();
        Assert.NotNull((await f.Db.DocumentPurgeRecords.SingleAsync()).FilesCleanedAt);
        f.Files.Verify(s => s.DeleteFileAsync("final.pdf", "documents"), Times.Never);
    }

    [Fact]
    public async Task UnsignedDraftFilesAreStillRemoved()
    {
        await using var f = new Fixture(); var doc = await f.Seed();
        await f.Db.Database.ExecuteSqlRawAsync("DELETE FROM Signatures");
        var tracked = await f.Db.Documents.IgnoreQueryFilters().SingleAsync();
        tracked.Status = "Draft"; tracked.IncomingDirectionPath = null;
        await f.Db.SaveChangesAsync(); f.Db.ChangeTracker.Clear();
        await f.Service.PurgeAsync(doc.Id, f.Admin, f.Request(doc));
        Assert.Empty(await f.Db.SignatureEvidence.ToListAsync());
        f.Files.Verify(s => s.DeleteFileAsync("final.pdf", "documents"), Times.Once);
    }

    [Fact]
    public async Task DatabaseFailureRollsBackEvidence_AndNeverTouchesStorage()
    {
        await using var f = new Fixture(); var doc = await f.Seed();
        await f.Db.Database.ExecuteSqlRawAsync("CREATE TRIGGER reject_purge BEFORE INSERT ON DocumentPurgeRecords BEGIN SELECT RAISE(ABORT, 'audit unavailable'); END;");
        await Assert.ThrowsAsync<DbUpdateException>(() => f.Service.PurgeAsync(doc.Id, f.Admin, f.Request(doc)));
        f.Db.ChangeTracker.Clear();
        Assert.Single(await f.Db.Documents.IgnoreQueryFilters().ToListAsync());
        Assert.Single(await f.Db.SignatureEvidence.ToListAsync());
        f.Files.Verify(s => s.DeleteFileAsync(It.IsAny<string>(), It.IsAny<string>()), Times.Never);
    }
}
