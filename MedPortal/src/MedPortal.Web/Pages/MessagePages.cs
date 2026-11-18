using MedPortal.Application.Portal;
using MedPortal.Infrastructure.Identity;
using MedPortal.Web.Auth;
using MedPortal.Web.Portal;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace MedPortal.Web;

[Authorize(Policy = PortalPolicies.Messages)]
public sealed class MessagesModel(IMessagingPortal portal) : WorkspacePage
{
    [BindProperty(SupportsGet = true)]
    public Guid? Thread { get; set; }
    [BindProperty]
    public string? Body { get; set; }
    public Inbox Data { get; private set; } = new([], [], null, []);
    private bool IsDoctor => User.IsInRole(PortalRoles.Doctor) && User.HasClaim("amr", "mfa");

    public Task<IActionResult> OnGetAsync(CancellationToken ct) => ReadAsync(() => LoadAsync(ct));

    public Task<IActionResult> OnPostStartAsync(Guid contactId, CancellationToken ct) =>
        SubmitAsync(async () => Thread = await portal.StartAsync(Actor, IsDoctor, contactId, ct),
            () => LoadAsync(ct), () => RedirectToPage(new { thread = Thread }), "Диалог открыт.");

    public Task<IActionResult> OnPostSendAsync(CancellationToken ct) =>
        SubmitAsync(() => Thread is { } id
                ? portal.SendAsync(Actor, IsDoctor, id, Body?.Trim() ?? "", ct)
                : throw PortalIssue.Missing(),
            () => LoadAsync(ct), () => RedirectToPage(new { thread = Thread }), "Сообщение отправлено.");

    private async Task LoadAsync(CancellationToken ct) => Data = await portal.ReadAsync(Actor, IsDoctor, Thread, ct);
}
