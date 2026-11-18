using MedPortal.Infrastructure.Identity;
using MedPortal.Web.Auth;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Mvc;

namespace MedPortal.Web.Account;

public sealed class IndexModel(UserManager<PortalUser> users, IAuthorizationService authorization) : AccountPage
{
    public string RoleName { get; private set; } = "";
    public string? Email { get; private set; }
    public bool Staff { get; private set; }
    public bool WorkspaceAuthorized { get; private set; }
    public bool TwoFactorEnabled { get; private set; }
    public string WorkspacePage { get; private set; } = "/Patient/Index";

    public async Task<IActionResult> OnGetAsync(bool settings = false)
    {
        var user = await users.GetUserAsync(User);
        if (user is null)
            return Challenge();

        Email = user.Email;
        TwoFactorEnabled = await users.GetTwoFactorEnabledAsync(user);
        var (policy, caption) = User.IsInRole(PortalRoles.Admin) ? (PortalPolicies.Admin, "Администратор")
            : User.IsInRole(PortalRoles.Doctor) ? (PortalPolicies.Doctor, "Врач")
            : (PortalPolicies.Patient, "Пациент");

        RoleName = caption;
        Staff = policy != PortalPolicies.Patient;
        WorkspacePage = policy switch
        {
            PortalPolicies.Admin => "/Admin/Index",
            PortalPolicies.Doctor => "/Doctor/Index",
            _ => "/Patient/Index"
        };
        WorkspaceAuthorized = (await authorization.AuthorizeAsync(User, policy)).Succeeded;
        if (WorkspaceAuthorized && !settings)
            return RedirectToPage(WorkspacePage);
        return Page();
    }
}
