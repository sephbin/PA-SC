# PESP roof sheeting build (ported from redback-cli/portal)

Grasshopper writes one `issue.json` per roof issue (see `docs/issue-format.md`); `build/build.py` turns it into
marking plans (HTML + PDF), a cutting list (HTML + PDF + XLSX), QA checks and a 3D page. The Django `portal`
app then delivers the result to the client.

## Workflow (run on your PC: the PDF step needs Chrome or Edge, which PythonAnywhere does not have)

    pip install jinja2 openpyxl
    python portal/roofing/build/build.py portal/roofing/issues/PESP-PAV/A        # -> portal/roofing/site/PESP-PAV/A/
    python manage.py import_issue portal/roofing/site/PESP-PAV/A --publish       # local test
    # then upload portal/roofing/site/PESP-PAV/A to the server and run import_issue there

Extra model files for the client (ifc, dxf, 3dm ...) can be put in `<issue folder>/models/` before importing;
they appear as downloads next to the PDFs and XLSX.

`issues/` (issue.json per project), `gh/` (the Grasshopper definitions), `ifc/` and `site/` (generated output) hold client
project data. They are gitignored on purpose and live only on your PC; only the build code is in git.
