import altair as alt
import pandas as pd
import streamlit as st

import data
from data import core

db = data.get_db()

data.page_header(
    "Companies",
    "One record per host organisation. A new company is blocked when its GSTIN matches an existing one, or its "
    "name and city match once case, punctuation and suffixes such as \"Pvt\" and \"Ltd\" are ignored.")

df = data.internships_df(db)
counts = df.groupby("Company").size()
table = pd.DataFrame([{**c, "Interns": int(counts.get(c["name"], 0))} for c in db["companies"]])

left, right = st.columns([1.2, 1], gap="large")
with left:
    q = st.text_input("Search", placeholder="Name or city", label_visibility="collapsed")
    view = table
    if q:
        view = table[table["name"].str.contains(q, case=False) | table["city"].str.contains(q, case=False)]
    st.dataframe(view.rename(columns={"company_id": "ID", "name": "Company", "city": "City", "gstin": "GSTIN"}),
                 hide_index=True, height=420,
                 column_config={"Interns": st.column_config.ProgressColumn(
                     "Interns", format="%d", min_value=0, max_value=int(table["Interns"].max()))})
with right:
    st.markdown("**Top hosts**")
    top = table.nlargest(10, "Interns")
    st.altair_chart(alt.Chart(top).mark_bar(color=data.BLUE, size=16).encode(
        y=alt.Y("name:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220, minExtent=150)), x=alt.X("Interns:Q", title="Interns"),
        tooltip=["name", "city", "Interns"]).properties(height=380), use_container_width=True)

st.subheader("Add a company")
with st.form("add_company", border=True):
    a, b, c = st.columns([1.5, 1, 1])
    name = a.text_input("Company name", placeholder="Try: COPPERLEAF ANALYTICS PRIVATE LIMITED")
    city = b.text_input("City", placeholder="Hyderabad")
    gstin = c.text_input("GSTIN", max_chars=15, placeholder="Optional")
    ok = st.form_submit_button("Check and add", type="primary", icon=":material/add:")
if ok:
    rec = {"name": name.strip(), "city": city.strip(), "gstin": gstin.strip()}
    if not rec["name"] or not rec["city"]:
        st.error("Enter a name and city.", icon=":material/block:")
    elif dup := core.find_duplicate(rec, db["companies"]):
        st.error(f"Duplicate (BR-05): matches **{dup['name']}, {dup['city']}** ({dup['company_id']}, GSTIN "
                 f"{dup['gstin']}). Normalised name compared: \"{core.normalise_company(rec['name'])}\".",
                 icon=":material/block:")
    else:
        rec["company_id"] = f"C{len(db['companies']) + 1:03d}"
        rec["gstin"] = rec["gstin"].upper()
        db["companies"].append(rec)
        data.audit(db, "Placement Officer", "Company created", f"{rec['company_id']} {rec['name']}")
        st.success(f"Added {rec['name']} ({rec['company_id']}).", icon=":material/check_circle:")
