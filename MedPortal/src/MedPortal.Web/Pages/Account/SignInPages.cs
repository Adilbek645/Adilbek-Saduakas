using System.ComponentModel.DataAnnotations;
using MedPortal.Infrastructure.Identity;
using MedPortal.Web.Auth;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Mvc;

namespace MedPortal.Web.Account;

[AllowAnonymous]
public sealed class LoginModel(SignInManager<PortalUser> signIn) : AccountPage
{
    [BindProperty, EmailAddress, Required, StringLength(254)]
    public string Email { get; set; } = "";
    [BindProperty, Required, StringLength(128)]
    public string Password { get; set; } = "";
    [BindProperty(SupportsGet = true)]
    public string? ReturnUrl { get; set; }

    public IActionResult OnGet() =>
        User.Identity?.IsAuthenticated == true ? RedirectToPage("/Index") : Page();

    public async Task<IActionResult> OnPostAsync()
    {
        if (User.Identity?.IsAuthenticated == true)
            return RedirectToPage("/Index");
        if (!ModelState.IsValid)
            return InvalidSignIn();

        var result = await signIn.PasswordSignInAsync(Email.Trim(), Password,
            isPersistent: false, lockoutOnFailure: true);
        if (result.RequiresTwoFactor)
            return RedirectToPage("TwoFactor", new { returnUrl = Url.IsLocalUrl(ReturnUrl) ? ReturnUrl : null });
        return result.Succeeded ? GoToAccount(ReturnUrl) : InvalidSignIn();
    }
}

[AllowAnonymous]
public sealed class TwoFactorModel(SignInManager<PortalUser> signIn, UserManager<PortalUser> users) : AccountPage
{
    [BindProperty, Required, StringLength(32)]
    public string Code { get; set; } = "";
    [BindProperty(SupportsGet = true)]
    public string? ReturnUrl { get; set; }

    public async Task<IActionResult> OnGetAsync() =>
        await signIn.GetTwoFactorAuthenticationUserAsync() is null ? RedirectToPage("Login") : Page();

    public async Task<IActionResult> OnPostAsync()
    {
        if (await signIn.GetTwoFactorAuthenticationUserAsync() is null)
            return RedirectToPage("Login");

        var code = Code?.Trim();
        if (!ModelState.IsValid || code is not { Length: 6 } || !code.All(char.IsAsciiDigit))
            return InvalidSignIn();

        var result = await signIn.TwoFactorAuthenticatorSignInAsync(code, isPersistent: false, rememberClient: false);
        return result.Succeeded ? GoToAccount(ReturnUrl) : InvalidSignIn();
    }

    public async Task<IActionResult> OnPostRecoveryAsync()
    {
        var user = await signIn.GetTwoFactorAuthenticationUserAsync();
        if (user is null)
            return RedirectToPage("Login");

        if (!ModelState.IsValid || !await signIn.CanSignInAsync(user) || !await users.GetTwoFactorEnabledAsync(user)
            || await users.IsLockedOutAsync(user))
            return InvalidSignIn();

        var result = await signIn.TwoFactorRecoveryCodeSignInAsync(Code.Trim());
        if (result.Succeeded)
            return GoToAccount(ReturnUrl);

        await users.AccessFailedAsync(user);
        return InvalidSignIn();
    }
}

[Authorize(Policy = PortalPolicies.SignOut)]
public sealed class LogoutModel(SignInManager<PortalUser> signIn) : AccountPage
{
    public async Task<IActionResult> OnPostAsync()
    {
        await signIn.SignOutAsync();
        return RedirectToPage("Login");
    }
}

[AllowAnonymous]
public sealed class AccessDeniedModel : AccountPage
{
    public void OnGet() => Response.StatusCode = StatusCodes.Status403Forbidden;
}
