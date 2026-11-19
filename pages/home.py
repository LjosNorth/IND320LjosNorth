"""
Home page
greeting visitors, for now has no utility
"""

import streamlit as st


class HomePage:
    def runpage(self):
        st.set_page_config(page_title="Plots", page_icon="📊", layout="centered")
        st.title("IND320 project webpage", text_alignment="center")
        st.markdown(
            ":red-badge[:ledger: nameTBD] :green-badge[:heart: pog font no?]",
            text_alignment="center",
        )
        ascii = """
        ──┬───────────────┬───┬───────────────┬───────────┐
        S │               │   │               │           │
        │ └─┐ ┌───┐ ──────┘ │ │ ──┐ ┌───────┐ └───────┐ │ │
        │   │ │   │         │     │ │       │         │ │ │
        ├── ├─┘ │ │ ────────┼─┬───┘ ├───┐ ──┼─────┬── │ │ │
        │   │   │ │         │ │     │   │   │     │   │ │ │
        │ ──┘ ┌─┤ ├──────── │ │ ────┘ │ └─┐ │ ──┐ │ ┌─┴─┤ │
        │     │ │ │           │       │   │ │   │   │   │ │
        ├─────┘ │ └─┐ ──────┬─┴───────┴─┐ │ ├── ├───┘ │ │ │
        │       │   │       │           │ │ │   │     │ │ │
        │ ┌───┐ ├─┐ ├────── │ ────────┐ │ │ │ ──┤ │ ┌─┘ │ │
        │ │   │ │ │ │       │         │   │ │   │ │ │     │
        │ │ ──┤ │ │ │ ┌───┐ └─┬────── ├───┘ ├── │ │ └─┬── │
        │ │   │   │ │ │   │   │       │     │   │ │   │   │
        │ │ │ │ ┌─┘ │ │ │ ├───┤ ────┬─┴───┐ │ ┌─┘ ├─┐ └───┤
        │ │ │   │   │ │ │ │   │     │     │ │ │   │ │     │
        │ ├─┴───┘ ┌─┴─┤ │ │ │ │ ┌── │ ──┐ │ │ └─┐ │ ├──── │
        │ │       │   │ │   │ │ │   │   │   │   │   │     │
        │ │ ──────┘ │ │ ├───┘ └─┘ ┌─┘ │ └───┴── └───┘ ┌── │
        │           │   │         │   │               │   E
        └───────────┴───┴─────────┴───┴───────────────┴────
                                                    E = END
                                                  S = START"""
        with st.expander("Solve this maze!"):
            st.text(ascii, text_alignment="center", width="stretch")

        st.divider()
        markdownWall = """
        Hello and welcome to this<sup>tm</sup> streamlit page for the **Data 2 Decision** course at NMBU
        This (home)Page will serve as your entry point and exists primarily to:\n
        <- Point to that nice sidebar i have here
        """
        st.markdown(markdownWall, unsafe_allow_html=True)

    def run(self):
        self.runpage()


if __name__ == "__main__":
    HomePage().run()
