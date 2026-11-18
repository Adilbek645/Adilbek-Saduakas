using FluentValidation;
using MedPortal.Domain;

namespace MedPortal.Application.Validation;

public sealed class LabReportDetailsValidator : AbstractValidator<LabReportDetails>
{
    public LabReportDetailsValidator()
    {
        RuleFor(report => report.Name).NotEmpty().MaximumLength(200);
        RuleFor(report => report.Readings).NotEmpty();
        RuleForEach(report => report.Readings).ChildRules(reading =>
        {
            reading.RuleFor(item => item.Name).NotEmpty().MaximumLength(200);
            reading.RuleFor(item => item.Unit).MaximumLength(40);
            reading.RuleFor(item => item.ReferenceHigh)
                .Must((item, high) => item.ReferenceLow is null || high is null || item.ReferenceLow <= high)
                .WithMessage("Верхняя граница должна быть не ниже нижней.");
        });
    }
}
