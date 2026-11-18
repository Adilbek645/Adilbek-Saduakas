using System.Security.Claims;
using MedPortal.Application.Portal;
using MedPortal.Web.Account;
using Microsoft.AspNetCore.Mvc;

namespace MedPortal.Web.Portal;

public abstract class WorkspacePage : AccountPage
{
    protected Guid Actor => Guid.Parse(User.FindFirstValue(ClaimTypes.NameIdentifier)!);

    protected async Task<IActionResult> SubmitAsync(Func<Task> work, Func<Task> reload,
        Func<IActionResult> redirect, string notice)
    {
        if (ModelState.IsValid)
        {
            try
            {
                await work();
                TempData["Toast"] = notice;
                return redirect();
            }
            catch (PortalIssue issue) when (issue.Hidden)
            {
                return NotFound();
            }
            catch (PortalIssue issue)
            {
                ModelState.AddModelError(string.Empty, issue.Message);
            }
        }
        return await ReadAsync(reload);
    }

    protected async Task<IActionResult> ReadAsync(Func<Task> load)
    {
        try
        {
            await load();
            return Page();
        }
        catch (PortalIssue issue) when (issue.Hidden)
        {
            return NotFound();
        }
    }

    protected async Task<IActionResult> DownloadAsync(Func<Task<AttachmentDownload>> download)
    {
        try
        {
            var item = await download();
            return File(item.Content, item.ContentType, item.Name);
        }
        catch (PortalIssue issue) when (issue.Hidden)
        {
            return NotFound();
        }
    }
}
