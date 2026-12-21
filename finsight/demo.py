"""Small fictional dataset for a reproducible, offline demonstration."""
from .config import DATA_DIR
from .ingestion import store_raw
from .storage import documents

DEMO_NAME = "Northstar Devices (fictional)"
SAMPLES = [
    ("2024-02-15", "10-K", "Annual report", """Item 1A. Risk Factors
Competition from lower priced devices may reduce demand for our products. Supply chain interruptions at component suppliers could delay manufacturing and increase costs.
Item 7. Management Discussion
Management reported strong growth in subscription demand. We expect operating expenses to increase as we expand service capacity. Revenue was $820 million in the year."""),
    ("2025-02-14", "10-K", "Annual report", """Item 1A. Risk Factors
Competition from lower priced devices may reduce demand for our products. Supply chain interruptions at component suppliers could delay manufacturing. Changes in regulation may increase compliance costs.
Item 7. Management Discussion
Management reported improved subscription demand. We anticipate continued growth in services. Revenue was $910 million in the year."""),
    ("2025-02-16", "Transcript", "Earnings call", """CEO: Management sees strong demand for subscriptions. We expect growth in services as customers adopt new products.
CFO: We anticipate higher operating expenses as we expand capacity. Supply chain delays remain a concern for manufacturing."""),
]


def seed_demo(root=DATA_DIR):
    if documents("DEMO", root):
        return
    import html
    for i, (day, form, title, text) in enumerate(SAMPLES):
        doc = dict(id=f"demo-{i}", ticker="DEMO", company=DEMO_NAME, form=form,
                   filing_date=day, period_end=day[:4] + "-12-31", source_url="",
                   source_type="Fictional demo", title=title)
        if form == "Transcript":
            store_raw(doc, text.encode(), "txt", root)
        else:
            raw = "<html><body>" + "".join(f"<p>{html.escape(line)}</p>" for line in text.splitlines()) + "</body></html>"
            store_raw(doc, raw.encode(), "html", root)
