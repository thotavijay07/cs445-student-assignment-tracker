from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
ASSETS = ROOT / "presentation_assets"
NAVY = RGBColor(16, 38, 58)
TEAL = RGBColor(11, 130, 123)
INK = RGBColor(28, 48, 66)
MUTED = RGBColor(87, 108, 125)
PALE = RGBColor(232, 244, 243)
WHITE = RGBColor(255, 255, 255)
RED = RGBColor(174, 48, 48)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]

def textbox(slide, x, y, w, h, text, size=18, color=INK, bold=False, font="Aptos"):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear(); tf.word_wrap = True
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line; p.font.name = font; p.font.size = Pt(size)
        p.font.bold = bold; p.font.color.rgb = color
        p.space_after = Pt(7)
    return box

def base(title, tag, time, ids, dark=False):
    mark = tag[-1]
    s = prs.slides.add_slide(blank)
    bg = s.background.fill; bg.solid(); bg.fore_color.rgb = NAVY if dark else WHITE
    if not dark:
        band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(.16))
        band.fill.solid(); band.fill.fore_color.rgb = TEAL; band.line.fill.background()
        textbox(s, .65, .42, 11.9, .3, tag.upper(), 12, TEAL, True)
        textbox(s, .65, .84, 12, .65, title, 27, NAVY, True)
        line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(.62), Inches(7.05), Inches(12.1), Inches(.015))
        line.fill.solid(); line.fill.fore_color.rgb = RGBColor(187, 211, 217); line.line.fill.background()
        textbox(s, .68, 7.12, 10.7, .2, ids, 9, MUTED)
        textbox(s, 11.75, 7.1, .8, .22, time, 10, MUTED)
        lab = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(12.45), Inches(7.04), Inches(.48), Inches(.4))
        lab.fill.solid(); lab.fill.fore_color.rgb = {"H": TEAL, "A": NAVY, "X": RED}[mark]
        lab.line.fill.background(); lab.text_frame.text = mark
        lab.text_frame.paragraphs[0].font.color.rgb = WHITE
        lab.text_frame.paragraphs[0].font.bold = True
        lab.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
    return s

def image_contain(slide, path, x, y, w, h):
    from PIL import Image
    im = Image.open(path); iw, ih = im.size
    scale = min(w / iw, h / ih)
    ww, hh = iw * scale, ih * scale
    slide.shapes.add_picture(str(path), Inches(x+(w-ww)/2), Inches(y+(h-hh)/2), Inches(ww), Inches(hh))

# 1
s=base("Student Assignment Tracker", "Final project demo", "0:00", "CS445 · Student Assignment Tracker", True)
textbox(s,.85,1.25,11.7,1.05,"From requirements to a tested local application",31,WHITE,True)
textbox(s,.9,2.65,10.8,1.45,"Kiran Reddy Kommula\nCS445 · Final presentation",19,RGBColor(193,225,226))
textbox(s,.9,5.55,11.4,.8,"15-minute presentation  |  Live demo included  |  5-minute Q&A",17,WHITE)

# 2 requirements
s=base("Students need one private place to plan coursework","Project and requirements · A","2:00","FR-01–14 · NFR-01–08 · UC-01–04")
textbox(s,.75,1.75,5.4,4.9,"STUDENT NEED\nTrack deadlines across courses, update changes, finish work, and avoid missed due dates. The system is standalone and does not connect to Canvas.\n\nCORE REQUIREMENTS\nFR-05 required fields on save\nFR-06 edit own assignment\nFR-08 Pending / Completed\nFR-09 earliest deadline first\nFR-12/13 optional 24-hour reminder\nFR-14 progress counts",18,INK)
textbox(s,6.5,1.75,5.9,4.8,"QUALITY TARGETS\nNFR-01: p95 list request ≤2 seconds at 50 users and 500 records each\nNFR-03: deny every cross-account access attempt\nNFR-02/04/05/06/07/08: TLS, usability, availability, backups, browsers, reminder logs\n\nUSE CASES\nUC-01 Sign in\nUC-02 Create assignment\nUC-03 View upcoming\nUC-04 Configure reminders",18,INK)

# 3 use case diagrams
s=base("The use cases define student and admin boundaries","Requirements model · A","0:45","UC-01–04 · FR-01–14 · NFR-03")
image_contain(s,ASSETS/"srs_assignment_usecases.png",.7,1.65,5.7,4.8)
image_contain(s,ASSETS/"srs_planning_usecases.png",6.7,1.65,5.8,4.8)

# 4 model compare
s=base("Phase 2 fixed a sequencing ambiguity from Phase 1","System models · A","0:45","UC-02 · FR-05 · NFR-03")
textbox(s,.85,1.85,5.5,4.5,"PHASE 1 · HUMAN-LED\nSequence diagram: 2/2\nActivity diagram: 2/2\nData-flow diagram: 1.5/2\n\nThe human model set out the main flow and ownership boundary.",19,INK)
textbox(s,6.7,1.85,5.7,4.5,"PHASE 2 · AI-ASSISTED, REVIEWED\nFinal model scores: 2/2 each\n\nThe first AI sequence placed the server request before checking whether the request arrived. The reviewed revision moved that failure branch before processing; a lost reply after commit remains a documented edge case.",19,INK)

# 5 architecture
s=base("Layered design keeps private data behind the service","Proposed architecture · A","0:30","NFR-03 · NFR-01 · NFR-08")
textbox(s,.9,1.85,5.6,4.9,"PROPOSED DESIGN\nWeb UI → application services → assignment repository → database\nReminder worker → email provider interface\n\nNFR-03 drove owner-scoped service/repository operations. NFR-01 informed indexed, bounded list queries.",20,INK)
textbox(s,6.65,1.85,5.7,4.9,"RUNNING IMPLEMENTATION\nOne local Python HTTP server + SQLite\nSeparate reminder worker module and provider interface\nMaintenance CLI for accounts and backups\n\nThe submitted code is a local educational app, not a deployed version of the proposed production architecture.",19,INK)

# 6 spec/prompt
s=base("UC-02 rules drove the prompt and validation","Spec-driven coding · X","2:15","UC-02 · FR-05 · NFR-03")
textbox(s,.75,1.7,5.8,5.0,"USER STORY\nAs a signed-in student, save an assignment and see it in Upcoming.\n\nRULES\nTitle, course, local due time, and IANA zone required. Missing field means field error and no save. Owner comes from session.\n\nGIVEN / WHEN / THEN\nGiven signed in and valid fields, when Save, then one owned Pending record appears.\nGiven a missing field, when Save, then show its error and save nothing.",16,INK)
textbox(s,6.85,1.7,5.7,5.0,"PROMPT EXCERPT\n“Use Python and SQLite. Derive owner from session; scope each query and update. Reject missing UC-02 fields with field-specific errors. Add HTTP tests for valid save, missing fields, ordering, and cross-account denial.”\n\nAI PRODUCED\nInitial local server and tests. We added timezone data, fixed the overloaded listen queue, and expanded against remaining FRs: edit, confirmed delete, reminders, progress, admin disable, backups.\n\nCode/test status: X until student review.",15,INK)

# 7 trace chain
s=base("One feature traces from requirement through demo","End-to-end trace · X","0:45","FR-05 → UC-02 → model → spec → prompt → code → test → demo")
textbox(s,.9,2.0,11.6,3.9,"FR-05 required title/course/due/time zone\n↓\nUC-02 create assignment → assignment service / repository component\n↓\nSpec: invalid required field returns field error and saves nothing\n↓\nPrompt: enforce session owner and test missing fields\n↓\nCode: tracker_app/server.py → test_server.py::test_uc02_required_fields_rejected_without_save\n↓\nDemo: submit blank title; show error; Upcoming record count stays unchanged",20,INK)

# 8 demo
s=base("Live demo: sign in, save, edit, and handle an error","Live demo · X","3:00","UC-01 · UC-02 · UC-03 · FR-05/06/08/09/10/14")
textbox(s,.85,1.75,6.3,4.8,"DEMO RUN-OF-SHOW\n1. Sign in as demo student (UC-01)\n2. Add valid assignment; show Upcoming order (UC-02/03)\n3. Try blank title; show error with unchanged data\n4. Edit due time and notes (FR-06)\n5. Mark Completed; filter status (FR-08/10)\n6. Show Progress counts (FR-14)\n7. Explain reminder preview or actual SMTP setup (FR-12/13)",17,INK)
textbox(s,7.45,1.75,4.9,4.8,"LOCAL DEMO\nRun: `python server.py`\nURL: http://127.0.0.1:8000\nAccount: demo@example.com\nPassword: DemoPass123!\n\nGAP TO SAY ALOUD\nWithout SMTP settings, no email is sent; the app records a preview. Production HTTPS and availability are not provided by localhost.",17,INK)

# 9 testing
s=base("Thirteen tests pass; the NFR-01 local load target passes","Testing evidence · X","3:00","FR-02/04/05/06/07/08/09/10/11/12/13/14 · NFR-01/03/06")
textbox(s,.8,1.7,6.0,4.9,"13 PYTESTS PASSED\nUC-01 login/logout; FR-04 disabled account\nFR-05 validation; FR-06 edit; FR-07 confirmed delete\nFR-08 status; FR-09 order; FR-10 filter; FR-11 overdue\nFR-12/13 timing, one attempt, failure log\nFR-14 counts; NFR-03 owner isolation\nNFR-06 backup/restore\n\nAI code checked with HTTP-level functional tests and boundary tests.",16,INK)
textbox(s,7.15,1.75,5.0,4.6,"NFR-01 LOCAL LOAD\n50 simulated concurrent users\n500 assignments each\n150 list requests\np95 = 1.595 s\n150/150 within 2 s\n\nREMAINS UNVERIFIED\nNFR-02 deployed TLS\nNFR-04 10-person usability study\nNFR-05 monthly availability\nNFR-07 browser/viewport matrix\nSMTP provider delivery",17,INK)

# 10 AI reflection and close
s=base("Keep requirements and final verification human-led","Human vs. AI · X","2:00","FR-05 · NFR-01/03 · AI contribution disclosure")
textbox(s,.85,1.8,5.6,4.7,"WHERE AI HELPED\nDrafted implementation, tests, and load harness; generated Phase 2 model revisions.\n\nMISTAKE CAUGHT\nInitial load test failed with connection resets. Increasing the HTTP listen queue fixed the local 50-client run. Reminder schedule logic also needed a boundary correction.",18,INK)
textbox(s,6.7,1.8,5.6,4.7,"KEEP HUMAN-LED\nRequirement decisions, privacy review, real student usability testing, SMTP credentials, and release approval.\n\nLIMITS\nLocal tests do not establish production security, monthly uptime, or real email delivery. Code remains AI-generated until student review.",18,INK)

prs.save(OUT/"Student_Assignment_Tracker_Final_Presentation.pptx")
