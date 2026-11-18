using System.Net.Mail;
using FluentValidation;

namespace MedPortal.Application.Identity;

public sealed class Registration
{
    public string GivenName { get; set; } = "";
    public string FamilyName { get; set; } = "";
    public string Email { get; set; } = "";
    public string Password { get; set; } = "";
}

public sealed class RegistrationValidator : AbstractValidator<Registration>
{
    public RegistrationValidator()
    {
        RuleFor(x => x.GivenName).NotEmpty().MaximumLength(80)
            .WithName("Имя");
        RuleFor(x => x.FamilyName).NotEmpty().MaximumLength(80)
            .WithName("Фамилия");
        RuleFor(x => x.Email).Must(AccountEmail.IsValid)
            .WithName("Электронная почта");
        RuleFor(x => x.Password).NotEmpty().Length(12, 128)
            .WithName("Пароль");
    }
}

public static class AccountEmail
{
    public static bool IsValid(string? address) =>
        address is { Length: > 0 and <= 254 } &&
        !address.Any(char.IsControl) &&
        MailAddress.TryCreate(address, out var parsed) &&
        string.Equals(address, parsed.Address, StringComparison.Ordinal);
}
