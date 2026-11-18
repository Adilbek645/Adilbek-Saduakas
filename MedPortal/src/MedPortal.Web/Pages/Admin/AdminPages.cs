using MedPortal.Application.Portal;
using MedPortal.Domain;
using MedPortal.Web.Portal;
using Microsoft.AspNetCore.Mvc;

namespace MedPortal.Web.Admin;

public sealed class AdminHomeModel(IAdminPortal portal) : WorkspacePage
{
    public AdminHome Data { get; private set; } = new(0, 0, 0, 0);
    public async Task OnGetAsync(CancellationToken ct) => Data = await portal.HomeAsync(ct);
}

public sealed class AdminUsersModel(IAdminPortal portal) : WorkspacePage
{
    [BindProperty(SupportsGet = true)]
    public string? Search { get; set; }
    public IReadOnlyList<UserView> Items { get; private set; } = [];
    public async Task OnGetAsync(CancellationToken ct) => Items = await portal.UsersAsync(Search, ct);

    public Task<IActionResult> OnPostAccessAsync(Guid id, bool suspend, CancellationToken ct) =>
        SubmitAsync(() => portal.SetSuspendedAsync(Actor, id, suspend, ct), () => OnGetAsync(ct),
            () => RedirectToPage(new { search = Search }), suspend ? "Доступ приостановлен." : "Доступ восстановлен.");
}

public sealed class AdminDoctorsModel(IAdminPortal portal) : WorkspacePage
{
    [BindProperty]
    public string? Email { get; set; }
    [BindProperty]
    public string? Name { get; set; }
    [BindProperty]
    public string? Specialty { get; set; }
    public IReadOnlyList<DoctorView> Items { get; private set; } = [];
    public bool Adding { get; private set; }
    public async Task OnGetAsync(CancellationToken ct) => Items = await portal.DoctorsAsync(ct);

    public Task<IActionResult> OnPostAddAsync(CancellationToken ct)
    {
        Adding = true;
        return SubmitAsync(() => portal.AddDoctorAsync(Actor, Email?.Trim() ?? "", Name?.Trim() ?? "",
                Specialty?.Trim() ?? "", ct), () => OnGetAsync(ct), () => RedirectToPage(), "Аккаунт врача создан.");
    }

    public Task<IActionResult> OnPostBookableAsync(Guid id, bool bookable, CancellationToken ct) =>
        SubmitAsync(() => portal.SetBookableAsync(Actor, id, bookable, ct), () => OnGetAsync(ct),
            () => RedirectToPage(), bookable ? "Запись к врачу открыта." : "Запись к врачу закрыта.");
}

public sealed class AdminScheduleModel(IAdminPortal portal, PortalTime time) : WorkspacePage
{
    [BindProperty(SupportsGet = true)]
    public Guid? Doctor { get; set; }
    [BindProperty]
    public Guid SlotDoctor { get; set; }
    [BindProperty]
    public string? StartsAt { get; set; }
    [BindProperty]
    public string? EndsAt { get; set; }
    public IReadOnlyList<DoctorView> Doctors { get; private set; } = [];
    public IReadOnlyList<SlotView> Items { get; private set; } = [];
    public bool Adding { get; private set; }
    public async Task OnGetAsync(CancellationToken ct)
    {
        Doctors = await portal.DoctorsAsync(ct);
        Items = await portal.ScheduleAsync(Doctor, ct);
    }

    public Task<IActionResult> OnPostAddAsync(CancellationToken ct)
    {
        Adding = true;
        return SubmitAsync(() => portal.AddSlotAsync(Actor, SlotDoctor, time.Parse(StartsAt), time.Parse(EndsAt), ct),
            () => OnGetAsync(ct), () => RedirectToPage(new { doctor = Doctor }), "Слот добавлен.");
    }

    public Task<IActionResult> OnPostOpenAsync(Guid id, bool open, CancellationToken ct) =>
        SubmitAsync(() => portal.SetOpenAsync(Actor, id, open, ct), () => OnGetAsync(ct),
            () => RedirectToPage(new { doctor = Doctor }), open ? "Слот открыт." : "Слот закрыт.");
}

public sealed class AdminAuditModel(IAdminPortal portal) : WorkspacePage
{
    [BindProperty(SupportsGet = true)]
    public AuditResource? Resource { get; set; }
    [BindProperty(SupportsGet = true)]
    public AuditOutcome? Outcome { get; set; }
    public IReadOnlyList<AuditView> Items { get; private set; } = [];
    public async Task OnGetAsync(CancellationToken ct) => Items = await portal.AuditAsync(Actor, Resource, Outcome, ct);
}
