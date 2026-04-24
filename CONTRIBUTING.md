Contributing Guidelines – BIMv3
Thank you for your interest in contributing to BIMv3 Adaptive AI Infrastructure.

This document establishes the standards, responsibilities, and technical requirements for all contributions. By submitting code or documentation to this project, you agree to follow these guidelines in full, respect the original authorship, and ensure compliance with the licensing terms. Any use, modification, or redistribution is subject to explicit, notarized, and legally binding permission from the copyright holder, Nathanael David Sheean.

1. Core Engineering Principles
No Symbols
Contributions must not include symbols such as checkmarks, warning icons, emojis, or other non-textual markers in code, documentation, commit messages, or logs.

Clarity and Technical Rigor
All contributions must be written to the highest standards of clarity and precision. Code should be reviewable and maintainable by future developers without requiring the original author’s presence.

KISS Principle
Implement the simplest possible solution that fully meets requirements. Avoid complexity that does not directly serve the intended purpose.

Einstein Principle
Strive to make the complex simple without sacrificing accuracy or essential functionality.

Exact Intent
Code must do exactly what it is designed to do, with no hidden or undocumented side effects.

Maintainability
Contributions must be organized and structured to allow straightforward review, debugging, and extension. No contribution should increase long-term maintenance burden through unnecessary complexity or opaque logic.

Anti-Burnout Development
Avoid patterns, structures, or operational demands that will lead to developer fatigue, excessive context switching, or firefighting during execution.

Precise Comments Only
Comments must explain the reasoning behind an approach, not restate what the code is doing. Avoid redundant or excessive inline commentary.

2. Header and Formatting Standards
Markdown Documentation

Use # for top-level sections, ## for subsections, and ### for sub-subsections.

No decorative characters, emojis, or ASCII art in headers.

Keep headers plain, concise, and context-specific.

Configuration and Structured Files

Follow existing header and section formatting conventions for JSON, YAML, TOML, and other structured files.

Avoid characters in headers or keys that could break parsers (e.g., unescaped colons, quotation marks, special characters).

Maintain compatibility with automated parsing and documentation generation systems.

Stable Structure

Do not modify existing header hierarchy or naming conventions without prior approval from the project maintainer.

Changes that would affect downstream automation or tooling are prohibited unless reviewed and explicitly approved.

3. General Contribution Workflow
Fork the Repository
Create a personal fork of the BIMv3 repository.

Create a Feature Branch
Name branches using feature/<description> or fix/<description>.

Implement Changes
Ensure all changes follow the coding standards and architectural principles described in this document. Document non-obvious decisions in comments and commit messages.

Commit Standards
Each commit should represent a single logical change. Use descriptive, clear commit messages without symbols or emojis.

Pull Requests

Submit a pull request to the main repository once your feature or fix is complete.

Provide a detailed description of changes, including their purpose, scope, and any relevant testing notes.

Include any required configuration changes in the pull request description.

Review Process
All contributions undergo review by the maintainer. Be prepared to adjust your submission based on feedback.

4. Coding Standards
Modular Architecture
Implement features in a modular, extensible manner to ensure maintainability. Avoid monolithic or tightly coupled code.

Logging

Use Python’s logging module for all runtime messages.

Configure logging via the BIMV3_LOG_LEVEL environment variable.

Avoid print() statements in all runtime code.

Style Guides

Python: PEP 8 compliance is required.

JavaScript/React: Follow industry-standard React best practices, ensuring clean, maintainable code.

Documentation

Use clear, structured docstrings for all public classes, methods, and functions.

Provide usage examples where appropriate.

5. Testing and Validation
All new features or changes must include unit tests.

Run all tests locally and ensure they pass before submitting a pull request.

Confirm that your changes do not introduce performance regressions or compatibility issues.

6. Licensing and Intellectual Property
All accepted contributions become part of the original BIMv3 work and remain subject to its license.

By submitting code, you confirm that:

Your contributions are original and non-commercial.

You have the legal right to submit the contribution.

You grant the author full rights to reproduce, integrate, and distribute your submission as part of the project.

You will not relicense, rebrand, or redistribute the BIMv3 framework independently.

Refer to the full LICENSE file in the project root for complete legal terms.

7. Contact
For questions or clarification regarding contributions:

Nathanael David Sheean
Email: nsheean@gmail.com