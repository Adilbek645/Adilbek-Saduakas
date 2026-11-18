using System.Globalization;
using MedPortal.Application.Portal;
using MedPortal.Domain;
using MedPortal.Web.Portal;
using Microsoft.AspNetCore.Mvc;

namespace MedPortal.Web.Doctor;

public sealed class DoctorHomeModel(IDoctorPortal portal) : WorkspacePage
{
    public IReadOnlyList<AppointmentView> Upcoming { get; private set; } = [];
    public IReadOnlyList<SlotView> Slots { get; private set; } = [];

    public async Task OnGetAsync(CancellationToken ct)
    {
        Upcoming = await portal.AppointmentsAsync(Actor, true, ct);
        Slots = await portal.ScheduleAsync(Actor, ct);
    }
}

public sealed class DoctorScheduleModel(IDoctorPortal portal) : WorkspacePage
{
    public IReadOnlyList<AppointmentView> Appointments { get; private set; } = [];
    public IReadOnlyList<SlotView> Slots { get; private set; } = [];
    public async Task OnGetAsync(CancellationToken ct)
    {
        Appointments = await portal.AppointmentsAsync(Actor, false, ct);
        Slots = await portal.ScheduleAsync(Actor, ct);
    }
}

public sealed class DoctorPatientsModel(IDoctorPortal portal) : WorkspacePage
{
    public IReadOnlyList<PatientSummary> Items { get; private set; } = [];
    public async Task OnGetAsync(CancellationToken ct) => Items = await portal.PatientsAsync(Actor, ct);
}

[RequestSizeLimit(11 * 1024 * 1024)]
[RequestFormLimits(MemoryBufferThreshold = MedicalAttachment.MaxContentBytes + 1,
    MultipartBodyLengthLimit = MedicalAttachment.MaxContentBytes)]
public sealed class DoctorVisitModel(IDoctorPortal portal, PortalTime time) : WorkspacePage
{
    [BindProperty(SupportsGet = true)]
    public Guid Id { get; set; }
    public VisitView Data { get; private set; } = null!;
    public string? Editing { get; private set; }
    [BindProperty]
    public NoteForm Note { get; set; } = new();
    [BindProperty]
    public LabForm Lab { get; set; } = new();
    [BindProperty]
    public PrescriptionForm Rx { get; set; } = new();
    [BindProperty]
    public IFormFile? Attachment { get; set; }

    public Task<IActionResult> OnGetAsync(CancellationToken ct) => ReadAsync(async () =>
    {
        await LoadAsync(ct);
        if (Data.Encounter is { Note: var note })
            Note = new NoteForm
            {
                Summary = note.Summary, Plan = note.CarePlan,
                Diagnoses = string.Join(Environment.NewLine, note.Diagnoses.Select(d =>
                    d.Code is null ? d.Description : $"{d.Code} | {d.Description}"))
            };
        Rx.StartsAt = time.Input(time.Now);
    });

    public Task<IActionResult> OnGetAttachmentAsync(Guid attachmentId, CancellationToken ct) =>
        DownloadAsync(() => portal.DownloadAsync(Actor, attachmentId, ct));

    public Task<IActionResult> OnPostNoteAsync(CancellationToken ct) => EditAsync("note", async () =>
    {
        var diagnoses = (Note.Diagnoses ?? "").Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
            .Select(line =>
            {
                var parts = line.Split('|', 2, StringSplitOptions.TrimEntries);
                return parts.Length == 2 ? new Diagnosis(parts[0], parts[1]) : new Diagnosis(null, line);
            }).ToArray();
        await portal.SaveNoteAsync(Actor, Id, new EncounterNote(Note.Summary?.Trim() ?? "",
            diagnoses, Note.Plan?.Trim() ?? ""), ct);
    }, "Заключение сохранено.", ct);

    public Task<IActionResult> OnPostLabAsync(CancellationToken ct) => EditAsync("lab", async () =>
    {
        var active = Lab.Rows.Where(r => r.HasInput).ToArray();
        if (active.Length > 24)
            throw new PortalIssue("В одном анализе допустимо до 24 показателей.");
        var readings = active.Select(row => new LabReading(row.Name?.Trim() ?? "", ParseNumber(row.Value),
            row.Unit?.Trim() ?? "", OptionalNumber(row.Low), OptionalNumber(row.High))).ToArray();
        await portal.AddLabAsync(Actor, Id, new LabReportDetails(Lab.Name?.Trim() ?? "", readings), ct);
    }, "Результаты анализа добавлены.", ct);

    public Task<IActionResult> OnPostPrescriptionAsync(CancellationToken ct) => EditAsync("rx", async () =>
    {
        var directions = new PrescriptionDirections(Rx.Medication?.Trim() ?? "", Rx.Dose?.Trim() ?? "",
            Rx.Route?.Trim() ?? "", Rx.Frequency?.Trim() ?? "", Rx.Instructions?.Trim());
        await portal.AddPrescriptionAsync(Actor, Id, directions, time.Parse(Rx.StartsAt),
            string.IsNullOrWhiteSpace(Rx.EndsAt) ? null : time.Parse(Rx.EndsAt), ct);
    }, "Рецепт добавлен.", ct);

    public Task<IActionResult> OnPostRevokeAsync(Guid prescriptionId, CancellationToken ct) =>
        EditAsync("rx", () => portal.RevokePrescriptionAsync(Actor, Id, prescriptionId, ct), "Рецепт отозван.", ct);

    public Task<IActionResult> OnPostUploadAsync(CancellationToken ct) => EditAsync("upload", async () =>
    {
        if (Attachment is null || Attachment.Length is <= 0 or > MedicalAttachment.MaxContentBytes)
            throw new PortalIssue("Выберите файл размером до 10 МиБ.");
        var name = Path.GetFileName(Attachment.FileName.Replace('\\', '/'));
        if (string.IsNullOrWhiteSpace(name) || name.Length > 180 || name.Any(char.IsControl))
            throw new PortalIssue("Имя файла должно содержать не более 180 символов.");

        await using var buffer = new MemoryStream((int)Attachment.Length);
        await Attachment.CopyToAsync(buffer, ct);
        var bytes = buffer.ToArray();
        var type = FileType(bytes, Path.GetExtension(name).ToLowerInvariant());
        await portal.AddAttachmentAsync(Actor, Id, new AttachmentDownload(name, type, bytes), ct);
    }, "Файл добавлен к визиту.", ct);

    private static string FileType(ReadOnlySpan<byte> bytes, string ext)
    {
        if (ext == ".pdf" && bytes.StartsWith("%PDF-"u8))
            return "application/pdf";
        if (ext == ".png" && bytes.StartsWith(new byte[] { 137, 80, 78, 71, 13, 10, 26, 10 }))
            return "image/png";
        if ((ext is ".jpeg" or ".jpg") && bytes.StartsWith(new byte[] { 255, 216, 255 }))
            return "image/jpeg";
        throw new PortalIssue("Выберите PDF, PNG или JPEG. Содержимое файла должно соответствовать расширению.");
    }

    private static decimal ParseNumber(string? value)
    {
        if (!decimal.TryParse(value?.Trim().Replace(',', '.'), NumberStyles.AllowLeadingSign |
            NumberStyles.AllowDecimalPoint, CultureInfo.InvariantCulture, out var number))
            throw new PortalIssue("Введите показатели и референсы в числовом формате.");
        return number;
    }

    private static decimal? OptionalNumber(string? value) => string.IsNullOrWhiteSpace(value) ? null : ParseNumber(value);

    private Task<IActionResult> EditAsync(string editing, Func<Task> work, string notice, CancellationToken ct)
    {
        Editing = editing;
        return SubmitAsync(work, () => LoadAsync(ct), () => RedirectToPage(new { id = Id }), notice);
    }

    private async Task LoadAsync(CancellationToken ct) => Data = await portal.VisitAsync(Actor, Id, ct);

    public sealed class NoteForm
    {
        public string? Summary { get; set; }
        public string? Diagnoses { get; set; }
        public string? Plan { get; set; }
    }

    public sealed class LabForm
    {
        public string? Name { get; set; }
        public List<ReadingForm> Rows { get; set; } = [new()];
    }

    public sealed class ReadingForm
    {
        public string? Name { get; set; }
        public string? Value { get; set; }
        public string? Unit { get; set; }
        public string? Low { get; set; }
        public string? High { get; set; }
        public bool HasInput => new[] { Name, Value, Unit, Low, High }.Any(x => !string.IsNullOrWhiteSpace(x));
    }

    public sealed class PrescriptionForm
    {
        public string? Medication { get; set; }
        public string? Dose { get; set; }
        public string? Route { get; set; }
        public string? Frequency { get; set; }
        public string? Instructions { get; set; }
        public string? StartsAt { get; set; }
        public string? EndsAt { get; set; }
    }
}
