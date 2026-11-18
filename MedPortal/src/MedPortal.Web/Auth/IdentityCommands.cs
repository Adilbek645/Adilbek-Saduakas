using MedPortal.Application.Identity;
using MedPortal.Infrastructure.Identity;
using Microsoft.AspNetCore.Identity;

namespace MedPortal.Web.Auth;

internal static class IdentityCommands
{
    public static async Task<int> RunAsync(IServiceProvider services, bool provisionStaff)
    {
        await using var scope = services.CreateAsyncScope();
        var roles = scope.ServiceProvider.GetRequiredService<RoleManager<IdentityRole<Guid>>>();
        foreach (var role in new[] { PortalRoles.Patient, PortalRoles.Doctor, PortalRoles.Admin })
        {
            if (await roles.RoleExistsAsync(role))
                continue;
            if (!(await roles.CreateAsync(new IdentityRole<Guid>(role) { Id = Guid.NewGuid() })).Succeeded)
            {
                Console.Error.WriteLine($"Не удалось создать роль {role}.");
                return 1;
            }
        }

        if (!provisionStaff)
        {
            Console.WriteLine("Роли Patient, Doctor и Admin готовы.");
            return 0;
        }

        Console.Write("Роль (Doctor или Admin): ");
        var staffRole = Console.ReadLine()?.Trim();
        if (staffRole is not (PortalRoles.Doctor or PortalRoles.Admin))
        {
            Console.Error.WriteLine("Укажите Doctor или Admin.");
            return 1;
        }

        Console.Write("Почта сотрудника: ");
        var email = Console.ReadLine()?.Trim();
        if (email is null || !AccountEmail.IsValid(email))
        {
            Console.Error.WriteLine("Укажите адрес электронной почты.");
            return 1;
        }

        string? name = null;
        string? specialty = null;
        if (staffRole == PortalRoles.Doctor)
        {
            Console.Write("Имя врача для каталога: ");
            name = Console.ReadLine()?.Trim();
            Console.Write("Специальность: ");
            specialty = Console.ReadLine()?.Trim();
            if (name is not { Length: > 0 and <= 160 } || specialty is not { Length: > 0 and <= 120 })
            {
                Console.Error.WriteLine("Укажите имя до 160 символов и специальность до 120 символов.");
                return 1;
            }
        }

        var accounts = scope.ServiceProvider.GetRequiredService<AccountProvisioner>();
        var result = await accounts.InviteStaffAsync(email, staffRole, name, specialty, CancellationToken.None);
        if (!result.Succeeded)
        {
            Console.Error.WriteLine("Не удалось создать учётную запись. Проверьте, что адрес ещё не используется.");
            return 1;
        }

        Console.WriteLine("Учётная запись создана. Сотрудник запрашивает письмо подтверждения и задаёт пароль через восстановление.");
        return 0;
    }
}
