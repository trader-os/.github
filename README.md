# trader.os — GitHub defaults

The default issue templates and pull request template for every [trader-os](https://github.com/trader-os) repository without its own.

## Overview

The special `.github` repository of the [trader-os](https://github.com/trader-os) organization. GitHub reads it in two ways:

- Files under `.github/`, `SECURITY.md` and `SUPPORT.md` are the **defaults** for every repository in the organization that has no files of its own: issue templates, the pull request template, the security policy and the support page.
- `profile/README.md` is the **organization profile**, shown at the top of https://github.com/trader-os.

**Synced from Moraph Factory.** `.github/ISSUE_TEMPLATE/bug.md`, `work-item.md`, `decision-needed.md` and `.github/pull_request_template.md` are overwritten at each sync by `scripts/org-templates.mjs` in [moraph-com/factory](https://github.com/moraph-com/factory): change them there, not here, or the edit is lost. The issue forms (`epic.yml`, `feature.yml`, `initiative.yml`), `config.yml` and `SECURITY.md` are maintained in this repository.

## Features

- Default issue templates, each setting an organization issue type (Initiative > Epic > Feature / Task / Bug):
  - **Bug** (type Bug), **Work item** and **Decision needed** (type Task): Markdown templates.
  - **Feature request** (type Feature), **Epic** and **Initiative**: issue forms (YAML).
- Issue chooser links (`config.yml`): Report a security vulnerability (https://trust.moraph.com/vulnerability-reporting); Moraph support (https://support.moraph.com); Contact Moraph (https://www.moraph.com/contact); Moraph website (https://www.moraph.com). Blank issues are off (`blank_issues_enabled: false`), so people start from a template and answer its questions; use **Work item** when nothing else fits. Issues opened through the API are not affected.
- Default pull request template (`.github/pull_request_template.md`).
- Organization security policy (`SECURITY.md`), the default for every repository without its own.
- Organization support page (`SUPPORT.md`): the "Get support" link on issue pages, pointing to Moraph support (https://support.moraph.com) and Contact Moraph (https://www.moraph.com/contact). The default for every repository without its own.
- Organization profile (`profile/README.md`): what trader.os is part of, with links to Moraph, support, contact and vulnerability reporting.

## Tech stack

Markdown, Markdown issue templates and GitHub issue-form YAML. No build or runtime. One check in Python 3 with PyYAML (`.github/scripts/check_issue_forms.py`) validates the issue templates; the **Issue forms** workflow runs it on every pull request and push to `main`.

## Repository structure

```
.github/ISSUE_TEMPLATE/bug.md               Bug template (type Bug); synced from Moraph Factory
.github/ISSUE_TEMPLATE/config.yml           issue chooser: blank issues off; contact links
.github/ISSUE_TEMPLATE/decision-needed.md   Decision needed template (type Task); synced from Moraph Factory
.github/ISSUE_TEMPLATE/epic.yml             Epic form (type Epic)
.github/ISSUE_TEMPLATE/feature.yml          Feature request form (type Feature)
.github/ISSUE_TEMPLATE/initiative.yml       Initiative form (type Initiative)
.github/ISSUE_TEMPLATE/work-item.md         Work item template (type Task); synced from Moraph Factory
.github/pull_request_template.md            default pull request template; synced from Moraph Factory
.github/scripts/check_issue_forms.py        issue template check: forms, config.yml and Markdown front matter
.github/workflows/issue-forms.yml           Issue forms workflow: runs the check on pull requests and pushes to main
profile/README.md                           organization profile, shown on https://github.com/trader-os
README.md                                   this file
SECURITY.md                                 organization security policy (the default for every repository)
SUPPORT.md                                  organization support page (the default for every repository)
```

## Getting started

Prerequisites: write access to `trader-os/.github` and the GitHub CLI (`gh`) or a browser.

```sh
gh repo clone trader-os/.github
cd .github
# edit profile/README.md or a file under .github/ (not one of the four synced from Moraph Factory: see Overview)
```

Before opening a pull request that touches `.github/ISSUE_TEMPLATE/`, run the issue template check (Python 3):

```sh
pip install pyyaml==6.0.2
python .github/scripts/check_issue_forms.py .github/ISSUE_TEMPLATE
```

It prints `All 7 issue template file(s) are valid.` and exits 0, or names each broken file and exits 1. GitHub drops a broken form from the issue chooser of every trader-os repository without warning, so fix any error before you push. The same check runs in the **Issue forms** workflow on the pull request.

Nothing else to install or build. No environment variables or secrets.

## Deployment

Changes take effect as soon as they reach `main`: the default templates apply to every repository without its own, and the organization page shows `profile/README.md`. This repository must stay **public** for GitHub to use it. A repository with its own `.github/ISSUE_TEMPLATE/` folder or pull request template uses those instead.

## Related repositories

- [All trader-os repositories](https://github.com/orgs/trader-os/repositories).

## Security

Report vulnerabilities privately: see [SECURITY.md](SECURITY.md).

## License / ownership

Proprietary. All rights reserved.

<!-- factory:current-work -->

## Current work

What Moraph Factory's agents are working on in this repository, refreshed automatically (2026-12-30). Each issue holds the detail.

Nothing is in progress right now.

<!-- /factory:current-work -->
