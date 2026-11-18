using FluentValidation;
using MedPortal.Domain;

namespace MedPortal.Application.Portal;

public sealed class EncounterNoteValidator : AbstractValidator<EncounterNote>
{
    public EncounterNoteValidator()
    {
        RuleFor(x => x.Summary).NotEmpty().MaximumLength(4000)
            .WithMessage("Введите заключение длиной до 4000 символов.");
        RuleFor(x => x.CarePlan).MaximumLength(4000)
            .WithMessage("План наблюдения должен содержать не более 4000 символов.");
        RuleFor(x => x.Diagnoses).Must(items => items.Count <= 12)
            .WithMessage("Допустимо до 12 диагнозов.");
        RuleForEach(x => x.Diagnoses).ChildRules(rules =>
        {
            rules.RuleFor(x => x.Description).NotEmpty().MaximumLength(300)
                .WithMessage("Введите описание диагноза до 300 символов.");
            rules.RuleFor(x => x.Code).MaximumLength(24).WithMessage("Код диагноза слишком длинный.");
        });
    }
}

public sealed class PrescriptionDirectionsValidator : AbstractValidator<PrescriptionDirections>
{
    public PrescriptionDirectionsValidator()
    {
        RuleFor(x => x.Medication).NotEmpty().MaximumLength(200).WithMessage("Укажите название препарата до 200 символов.");
        RuleFor(x => x.Dose).NotEmpty().MaximumLength(100).WithMessage("Укажите дозировку до 100 символов.");
        RuleFor(x => x.Route).NotEmpty().MaximumLength(100).WithMessage("Укажите способ применения до 100 символов.");
        RuleFor(x => x.Frequency).NotEmpty().MaximumLength(150).WithMessage("Укажите частоту применения до 150 символов.");
        RuleFor(x => x.Instructions).MaximumLength(2000).WithMessage("Указания должны содержать не более 2000 символов.");
    }
}

public sealed class MessageValidator : AbstractValidator<string>
{
    public MessageValidator() =>
        RuleFor(x => x).NotEmpty().MaximumLength(3000).WithMessage("Введите сообщение длиной до 3000 символов.");
}
