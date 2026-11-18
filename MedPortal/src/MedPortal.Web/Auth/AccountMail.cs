using System.Net;
using System.Net.Mail;
using System.Text;
using System.Text.Encodings.Web;
using Microsoft.AspNetCore.WebUtilities;

namespace MedPortal.Web.Auth;

public sealed class AccountMail(IConfiguration configuration, IWebHostEnvironment environment, ILogger<AccountMail> logger)
{
    private static Uri PublicOrigin(IConfiguration configuration, IWebHostEnvironment environment)
    {
        var origin = configuration["Portal:PublicOrigin"] ?? (environment.IsDevelopment() ? "https://localhost:7243" : null);
        if (!Uri.TryCreate(origin, UriKind.Absolute, out var uri) || uri.Scheme != Uri.UriSchemeHttps ||
            uri.AbsolutePath != "/" || uri.Query.Length != 0 || uri.Fragment.Length != 0 || uri.UserInfo.Length != 0)
            throw new InvalidOperationException("Portal:PublicOrigin must be an HTTPS origin.");

        return uri;
    }

    internal static void ValidateConfiguration(IConfiguration configuration, IWebHostEnvironment environment)
    {
        PublicOrigin(configuration, environment);
        var host = configuration["Mail:Host"];
        if (environment.IsDevelopment() && string.IsNullOrWhiteSpace(host))
            return;

        if (string.IsNullOrWhiteSpace(host) || !MailAddress.TryCreate(configuration["Mail:From"], out _))
            throw new InvalidOperationException("Configure Mail:Host and Mail:From for SMTP.");
    }

    public string MakeLink(string relativePath, Guid userId, string token) =>
        QueryHelpers.AddQueryString(new Uri(PublicOrigin(configuration, environment), relativePath).AbsoluteUri,
            new Dictionary<string, string?>
        {
            ["userId"] = userId.ToString(),
            ["code"] = WebEncoders.Base64UrlEncode(Encoding.UTF8.GetBytes(token))
        });

    public static string? DecodeToken(string? code)
    {
        if (string.IsNullOrWhiteSpace(code) || code.Length > 2048)
            return null;
        try { return Encoding.UTF8.GetString(WebEncoders.Base64UrlDecode(code)); }
        catch (FormatException) { return null; }
    }

    public async Task SendLinkAsync(string address, string subject, string link, CancellationToken cancellationToken)
    {
        var host = configuration["Mail:Host"];
        var pickup = environment.IsDevelopment() && string.IsNullOrWhiteSpace(host);
        using var client = new SmtpClient();
        if (pickup)
        {
            var path = Path.Combine(environment.ContentRootPath, "App_Data", "mail");
            Directory.CreateDirectory(path);
            client.DeliveryMethod = SmtpDeliveryMethod.SpecifiedPickupDirectory;
            client.PickupDirectoryLocation = path;
        }
        else
        {
            client.Host = host ?? throw new InvalidOperationException("Configure Mail:Host.");
            client.Port = configuration.GetValue("Mail:Port", 587);
            client.EnableSsl = true;
            if (configuration["Mail:Username"] is { Length: > 0 } username)
                client.Credentials = new NetworkCredential(username, configuration["Mail:Password"]);
        }

        var from = configuration["Mail:From"] ?? (pickup ? "medportal@localhost" :
            throw new InvalidOperationException("Configure Mail:From."));
        using var message = new MailMessage(from, address)
        {
            Subject = subject,
            Body = $"<p><a href=\"{HtmlEncoder.Default.Encode(link)}\">{HtmlEncoder.Default.Encode(subject)}</a></p>",
            IsBodyHtml = true,
            BodyEncoding = Encoding.UTF8,
            SubjectEncoding = Encoding.UTF8
        };
        try
        {
            await client.SendMailAsync(message, cancellationToken);
        }
        catch (SmtpException)
        {
            logger.LogWarning("Account email delivery failed. Check the configured mail transport.");
        }
    }
}
