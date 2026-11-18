using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;

namespace MedPortal.Web.Account;

[ResponseCache(NoStore = true, Location = ResponseCacheLocation.None)]
public abstract class AccountPage : PageModel
{
    protected IActionResult GoToAccount(string? returnUrl = null) =>
        Url.IsLocalUrl(returnUrl) ? LocalRedirect(returnUrl) : RedirectToPage("/Index");

    protected IActionResult InvalidSignIn()
    {
        ModelState.AddModelError(string.Empty,
            "Не удалось войти. Проверьте введённые данные. Если было несколько попыток, подождите и попробуйте снова.");
        return Page();
    }
}
