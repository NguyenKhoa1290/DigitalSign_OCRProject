using Microsoft.AspNetCore.Authorization;

namespace ApiGateway;

public static class OcrAccessPolicy
{
    public static void Configure(AuthorizationOptions options) =>
        options.AddPolicy("ocrOperator", policy => policy.RequireAuthenticatedUser().RequireRole("Admin", "Clerk")
            .RequireAssertion(context => context.Resource is HttpContext http && IsDocumentPreparation(http.Request)));

    private static bool IsDocumentPreparation(HttpRequest request)
    {
        // Public OCR only prepares an existing document. Execution and Word export
        // go through Document Service; worker calls to OCR use internal service auth.
        var parts = (request.Path.Value ?? "").Trim('/').Split('/');
        if (parts.Length < 3 || !parts[0].Equals("api", StringComparison.OrdinalIgnoreCase)
            || !parts[1].Equals("ocr", StringComparison.OrdinalIgnoreCase)
            || !(parts[2].Equals("llm", StringComparison.OrdinalIgnoreCase) || parts[2].Equals("gemini", StringComparison.OrdinalIgnoreCase))) return false;
        if (HttpMethods.IsGet(request.Method))
            return parts.Length == 4 && parts[3].Equals("models", StringComparison.OrdinalIgnoreCase);
        return HttpMethods.IsPost(request.Method) && parts.Length == 6
            && parts[3].Equals("documents", StringComparison.OrdinalIgnoreCase)
            && Guid.TryParse(parts[4], out var id) && id != Guid.Empty
            && parts[5].Equals("input-info", StringComparison.OrdinalIgnoreCase);
    }
}
