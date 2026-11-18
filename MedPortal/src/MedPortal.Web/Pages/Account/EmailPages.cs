using System.ComponentModel.DataAnnotations;
using FluentValidation;
using MedPortal.Application.Identity;
using MedPortal.Infrastructure.Identity;
using MedPortal.Web.Auth;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Mvc;

namespace MedPortal.Web.Account;

[AllowAnonymous]
public sealed class RegisterModel(
    AccountProvisioner accounts,
    UserManager<PortalUser> users,
    IValidator<Registration> validator,
    AccountMail mail) : AccountPage
{
    [BindProperty]
    public Registration Input { get; set; } = new();
    public bool Submitted { get; private set; }

    public async Task<IActionResult> OnPostAsync(CancellationToken cancellationToken)
    {
        if (User.Identity?.IsAuthenticated == true)
            return RedirectToPage("/Index");

        Input.Email = Input.Email?.Trim() ?? "";
        var validation = await validator.ValidateAsync(Input, cancellationToken);
        foreach (var issue in validation.Errors)
            ModelState.AddModelError($"Input.{issue.PropertyName}", issue.PropertyName == nameof(Registration.Password)
                ? "Пароль должен содержать от 12 до 128 символов."
                : "Проверьте имя, фамилию и адрес почты.");
        if (!ModelState.IsValid)
            return Page();

        var result = await accounts.RegisterPatientAsync(Input, cancellationToken);
        if (!result.Succeeded && result.Errors.Any(error => error.Code is not ("DuplicateUserName" or "DuplicateEmail")))
        {
            ModelState.AddModelError(string.Empty, "Не удалось создать учётную запись. Попробуйте позже.");
            return Page();
        }

        if (result.Succeeded && await users.FindByEmailAsync(Input.Email) is { } user)
        {
            var token = await users.GenerateEmailConfirmationTokenAsync(user);
            await mail.SendLinkAsync(Input.Email, "Подтвердить почту MedPortal",
                mail.MakeLink("/Account/ConfirmEmail", user.Id, token), cancellationToken);
        }

        Submitted = true;
        return Page();
    }
}

[AllowAnonymous]
public sealed class EmailHelpModel(UserManager<PortalUser> users, AccountMail mail) : AccountPage
{
    [BindProperty, Required, EmailAddress, StringLength(254)]
    public string Email { get; set; } = "";
    public bool Submitted { get; private set; }
    public bool Confirm { get; private set; }

    public void OnGet(bool confirm = false) => Confirm = confirm;
    public Task<IActionResult> OnPostAsync(bool confirm, CancellationToken cancellationToken) =>
        HandleAsync(confirm, cancellationToken);

    private async Task<IActionResult> HandleAsync(bool confirm, CancellationToken cancellationToken)
    {
        Confirm = confirm;
        if (!AccountEmail.IsValid(Email?.Trim()))
            ModelState.AddModelError(nameof(Email), "Проверьте адрес электронной почты.");
        if (!ModelState.IsValid)
            return Page();

        var user = await users.FindByEmailAsync(Email!.Trim());
        if (user is not null && (confirm ? !user.EmailConfirmed : user.EmailConfirmed))
        {
            var token = confirm
                ? await users.GenerateEmailConfirmationTokenAsync(user)
                : await users.GeneratePasswordResetTokenAsync(user);
            var path = confirm ? "/Account/ConfirmEmail" : "/Account/ResetPassword";
            var subject = confirm ? "Подтвердить почту MedPortal" : "Задать пароль MedPortal";
            await mail.SendLinkAsync(user.Email!, subject, mail.MakeLink(path, user.Id, token), cancellationToken);
        }

        Submitted = true;
        return Page();
    }
}

[AllowAnonymous]
public sealed class ConfirmEmailModel(UserManager<PortalUser> users) : AccountPage
{
    [BindProperty(SupportsGet = true)]
    public Guid UserId { get; set; }
    [BindProperty(SupportsGet = true)]
    public string? Code { get; set; }
    public bool Confirmed { get; private set; }
    public bool CanConfirm => UserId != Guid.Empty && AccountMail.DecodeToken(Code) is not null;

    public async Task<IActionResult> OnPostAsync()
    {
        var token = AccountMail.DecodeToken(Code);
        var user = CanConfirm ? await users.FindByIdAsync(UserId.ToString()) : null;
        if (user is not null && token is not null)
            Confirmed = (await users.ConfirmEmailAsync(user, token)).Succeeded;
        if (!Confirmed)
            ModelState.AddModelError(string.Empty, "Ссылка недействительна или истекла. Запросите новое письмо.");
        return Page();
    }
}

[AllowAnonymous]
public sealed class ResetPasswordModel(UserManager<PortalUser> users) : AccountPage
{
    [BindProperty(SupportsGet = true)]
    public Guid UserId { get; set; }
    [BindProperty(SupportsGet = true)]
    public string? Code { get; set; }
    [BindProperty, Required(ErrorMessage = "Введите новый пароль."),
     StringLength(128, MinimumLength = 12, ErrorMessage = "Пароль должен содержать от 12 до 128 символов.")]
    public string Password { get; set; } = "";
    public bool Changed { get; private set; }
    public bool CanReset => UserId != Guid.Empty && AccountMail.DecodeToken(Code) is not null;

    public async Task<IActionResult> OnPostAsync()
    {
        if (!ModelState.IsValid)
            return Page();

        var token = AccountMail.DecodeToken(Code);
        var user = CanReset ? await users.FindByIdAsync(UserId.ToString()) : null;
        if (user is { EmailConfirmed: true } && token is not null)
            Changed = (await users.ResetPasswordAsync(user, token, Password)).Succeeded;
        if (!Changed)
            ModelState.AddModelError(string.Empty, "Ссылка недействительна или истекла. Запросите новое письмо.");
        return Page();
    }
}
