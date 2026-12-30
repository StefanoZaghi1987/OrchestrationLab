# Vision

## The problem

AI coding agents can carry out long implementation plans. The work often takes longer and costs more than expected, and the way to run it is chosen case by case, without a clear criterion. An agent asked to choose may lack the information it needs, or may pick the way that is easiest for itself.

## The goal

Give a developer, and any agent that helps them, a clear way to answer one question:

> I have an approved plan. What is the best way to run it today?

The answer must respect these priorities, in this order:

1. **Quality** of the result: correct, verified code that fits the plan.
2. **Time**, including the time of the person.
3. **Tokens**, almost as important as time. A method that uses up the available quota stops all work.

## What the project must offer

- **More than one way to work.** No single method fits every job. The project describes a small set of them and says when each one fits.
- **Attended and unattended work.** The user can stay near the session or leave it alone.
- **The user before and after.** Doubts, permissions and limits are settled before the run. Decisions and results are reviewed after it, and can be corrected.
- **A choice that can be delegated.** The user chooses by default. When the user asks the agent to choose, the agent has the information and the rules to do it well, and explains its reason.
- **A general core and specific adapters.** The method does not depend on one product. Claude Code is the first harness covered.
- **Modules that can change.** Tools and models change often. A new fact should change one page, not the whole project.
- **Tools, not only documents.** Each tool must solve a problem that the method has shown to be real.

## Scope

**Now:** from an approved plan to code that is ready for its final review.

**Next:** the review of specifications and plans, which can also be slow and costly. The evidence is collected in [the research note](research/reviewing-specs-and-plans.md).

**Outside the project:**

- a full development workflow with its phases and approval gates;
- a collection of general development skills;
- a graphical interface or a hosted service.

## Relation to ClaudeHarness

[ClaudeHarness](https://github.com/StefanoZaghi1987/ClaudeHarness) owns a spec-driven workflow: its phases, approval gates and tool catalogue. OrchestrationLab owns one part: how the implementation phase is run. Each project can be used without the other. The reasons for two repositories are in [ADR-001](decisions/ADR-001-separate-repository.md).
