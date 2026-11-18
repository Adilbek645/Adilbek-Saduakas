using MedPortal.Infrastructure.Identity;
using MedPortal.Infrastructure.Persistence;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Mvc;

namespace MedPortal.Web.Account;

public sealed class SetupAuthenticatorModel(
    UserManager<PortalUser> users, SignInManager<PortalUser> signIn, PortalDbContext db) : AccountPage
{
    [BindProperty]
    public string? Password { get; set; }
    [BindProperty]
    public string? Code { get; set; }
    public string? Secret { get; private set; }
    public string[]? RecoveryCodes { get; private set; }
    public bool Enabled { get; private set; }

    public async Task<IActionResult> OnGetAsync()
    {
        var user = await users.GetUserAsync(User);
        if (user is null)
            return Challenge();

        Enabled = await users.GetTwoFactorEnabledAsync(user);
        return Page();
    }

    public async Task<IActionResult> OnPostBeginAsync()
    {
        var user = await users.GetUserAsync(User);
        if (user is null)
            return Challenge();

        Enabled = await users.GetTwoFactorEnabledAsync(user);
        if (Enabled)
            return Page();

        if (Password is not { Length: > 0 and <= 128 } ||
            !(await signIn.CheckPasswordSignInAsync(user, Password, lockoutOnFailure: true)).Succeeded)
        {
            ModelState.AddModelError(string.Empty, "Не удалось проверить пароль.");
            return Page();
        }

        Secret = await users.GetAuthenticatorKeyAsync(user);
        if (Secret is null)
        {
            if (!(await users.ResetAuthenticatorKeyAsync(user)).Succeeded)
                return SetupError();
            Secret = await users.GetAuthenticatorKeyAsync(user);
            await signIn.RefreshSignInAsync(user);
        }

        return Page();
    }

    public async Task<IActionResult> OnPostEnableAsync(CancellationToken cancellationToken)
    {
        var user = await users.GetUserAsync(User);
        if (user is null)
            return Challenge();

        Enabled = await users.GetTwoFactorEnabledAsync(user);
        if (Enabled)
            return Page();

        var code = Code?.Trim();
        if (code is not { Length: 6 } || !code.All(char.IsAsciiDigit) || await users.IsLockedOutAsync(user))
            return SetupError();

        if (!await users.VerifyTwoFactorTokenAsync(user, users.Options.Tokens.AuthenticatorTokenProvider, code))
        {
            await users.AccessFailedAsync(user);
            return SetupError();
        }

        await using var transaction = await db.Database.BeginTransactionAsync(cancellationToken);
        if (!(await users.SetTwoFactorEnabledAsync(user, true)).Succeeded ||
            await users.GenerateNewTwoFactorRecoveryCodesAsync(user, 10) is not { } codes)
            return SetupError();

        await transaction.CommitAsync(cancellationToken);
        RecoveryCodes = codes.ToArray();
        Enabled = true;
        await signIn.SignOutAsync();
        return Page();
    }

    private IActionResult SetupError()
    {
        ModelState.AddModelError(string.Empty, "Не удалось подключить 2FA. Проверьте код и начните настройку заново.");
        return Page();
    }
}
