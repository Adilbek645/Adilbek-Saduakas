using MedPortal.Application.Portal;
using MedPortal.Web.Portal;
using Microsoft.AspNetCore.Mvc;

namespace MedPortal.Web.Patient;

public sealed class PatientHomeModel(IPatientPortal portal) : WorkspacePage
{
    public PatientHome Data { get; private set; } = new([], [], []);
    public async Task OnGetAsync(CancellationToken ct) => Data = await portal.HomeAsync(Actor, ct);
}

public sealed class BookingModel(IPatientPortal portal) : WorkspacePage
{
    [BindProperty(SupportsGet = true)]
    public Guid? Specialty { get; set; }
    [BindProperty(SupportsGet = true)]
    public Guid? Doctor { get; set; }
    public IReadOnlyList<Choice> Specialties { get; private set; } = [];
    public IReadOnlyList<Choice> Doctors { get; private set; } = [];
    public IReadOnlyList<SlotView> Slots { get; private set; } = [];

    public async Task OnGetAsync(CancellationToken ct)
    {
        Specialties = await portal.SpecialtiesAsync(ct);
        Doctors = await portal.DoctorsAsync(Specialty, ct);
        if (Doctor is { } id && Doctors.All(d => d.Id != id))
            Doctor = null;
        Slots = await portal.AvailableAsync(Specialty, Doctor, ct);
    }

    public Task<IActionResult> OnPostAsync(Guid slotId, CancellationToken ct) =>
        SubmitAsync(() => portal.BookAsync(Actor, slotId, ct), () => OnGetAsync(ct),
            () => RedirectToPage("Appointments"), "Приём записан.");
}

public sealed class PatientAppointmentsModel(IPatientPortal portal) : WorkspacePage
{
    public IReadOnlyList<AppointmentView> Items { get; private set; } = [];
    public async Task OnGetAsync(CancellationToken ct) => Items = await portal.AppointmentsAsync(Actor, ct);
    public Task<IActionResult> OnPostCancelAsync(Guid id, CancellationToken ct) =>
        SubmitAsync(() => portal.CancelAsync(Actor, id, ct), () => OnGetAsync(ct),
            () => RedirectToPage(), "Приём отменён.");
}

public sealed class RecordModel(IPatientPortal portal) : WorkspacePage
{
    public IReadOnlyList<EncounterView> Visits { get; private set; } = [];
    public async Task OnGetAsync(CancellationToken ct) => Visits = await portal.RecordAsync(Actor, ct);
    public Task<IActionResult> OnGetAttachmentAsync(Guid id, CancellationToken ct) =>
        DownloadAsync(() => portal.DownloadAsync(Actor, id, ct));
}

public sealed class LabsModel(IPatientPortal portal) : WorkspacePage
{
    public IReadOnlyList<LabView> Items { get; private set; } = [];
    public async Task OnGetAsync(CancellationToken ct) => Items = await portal.LabsAsync(Actor, ct);
}

public sealed class PrescriptionsModel(IPatientPortal portal) : WorkspacePage
{
    public IReadOnlyList<PrescriptionView> Items { get; private set; } = [];
    public async Task OnGetAsync(CancellationToken ct) => Items = await portal.PrescriptionsAsync(Actor, ct);
}
