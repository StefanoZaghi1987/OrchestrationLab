# ADR-001: A separate repository for agent orchestration

## Status

Accepted

## Date

2026-12-22

## Context

The author already maintains ClaudeHarness, a Claude Code configuration for spec-driven development. It defines phases, approval gates, reviewer agents and a catalogue of skills. A new topic appeared: how to run an approved plan with AI agents, with good quality and limited time and tokens. It needs research, a method, tools and trials.

The question is whether this work belongs in ClaudeHarness or in a repository of its own.

## Decision

OrchestrationLab is a separate repository.

- ClaudeHarness owns the phases, the gates and the tool catalogue.
- OrchestrationLab owns how the implementation phase is run.
- Each repository links to the other and copies nothing from it.
- Skills built here can be imported into ClaudeHarness with its existing `skills-resync` mechanism.

## Alternatives considered

### A module inside ClaudeHarness

- For: one repository, one release process, one set of documents to maintain.
- Against: ClaudeHarness is tied to Claude Code, and its build requires every skill to declare that compatibility. The core here must also hold for other harnesses. Research and trials also change at a different pace from phases and gates.
- Rejected for these reasons.

### Method in ClaudeHarness, tools in a new repository

- For: stable ideas stay close to the workflow, and changing code lives apart.
- Against: every change to the method would touch two repositories, and the evidence would be separated from the rules it supports.
- Rejected.

## Consequences

- There is one more repository to maintain, with its own documentation and checks.
- The border must stay clear: a rule about phases or gates does not belong here.
- If the trials show that only one small skill is worth keeping, the project moves into ClaudeHarness and this repository is archived.
