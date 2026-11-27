"""
Shared area selection for the reservoir pages.

The selected area is stored once in ``st.session_state["selectedRegion"]``
and the radios on every page are seeded from it, so map clicks, page
changes and radios all update the same selection.
"""

import pandas as pd
import streamlit as st

AREA_TYPES = ["EL", "NO", "VASS"]
AREA_TYPE_KEY = "selectedAreaType"
SELECTED_REGION_KEY = "selectedRegion"


def areaNumberKey(areaType: str) -> str:
    """Widget key for one area type's number radio."""
    return f"selectedAreaNr_{areaType}"


def setSelectedRegion(areaType: str, areaNr: int) -> None:
    """Store a selection and seed the shared selector widgets.

    Call this *before* ``areaSelector`` renders on the current run (for
    example at the top of a page after reading a map click); assigning a
    widget key after its widget exists raises an error.
    """
    areaNr = int(areaNr)
    st.session_state[SELECTED_REGION_KEY] = {"omrType": areaType, "omrnr": areaNr}
    st.session_state[AREA_TYPE_KEY] = areaType
    if areaType != "NO":
        st.session_state[areaNumberKey(areaType)] = areaNr


def clickedArea(mapKey: str) -> tuple[str, int] | None:
    """Return ``(omrType, omrnr)`` from the last click on a pydeck map."""
    state = st.session_state.get(mapKey) or {}
    objects = (state.get("selection") or {}).get("objects") or {}
    for entries in objects.values():
        for feature in entries or []:
            try:
                # pydeck returns the whole GeoJSON feature; fall back to
                # the raw object for layers whose data is a property dict.
                props = feature.get("properties") or feature
                areaType = props.get("omrType")
                areaNr = props.get("omrnr")
                if areaType is not None and areaNr is not None:
                    return areaType, int(areaNr)
            except (AttributeError, TypeError, ValueError):
                continue
    return None


def applyMapSelection(mapKey: str) -> tuple[str, int] | None:
    """Apply a map click once and ignore stale selection state.

    Pydeck keeps the last selection in session state, so without this guard
    every rerun would re-apply the old clicked area and overwrite a user's
    change through the area radios.
    """
    clicked = clickedArea(mapKey)
    if clicked is None:
        return None

    seenKey = f"mapSelectionSeen_{mapKey}"
    if st.session_state.get(seenKey) == clicked:
        return None

    st.session_state[seenKey] = clicked
    setSelectedRegion(*clicked)
    return clicked


def _onTypeChange() -> None:
    """Radio callback: reset the number until the page can resolve it."""
    areaType = st.session_state[AREA_TYPE_KEY]
    st.session_state[SELECTED_REGION_KEY] = {"omrType": areaType, "omrnr": 0}


def _onNumberChange(areaType: str) -> None:
    """Radio callback: store the new area number."""
    st.session_state[SELECTED_REGION_KEY] = {
        "omrType": areaType,
        "omrnr": int(st.session_state[areaNumberKey(areaType)]),
    }


def areaSelector(dataFrame: pd.DataFrame, key: str | None = None) -> tuple[str, int]:
    """Render the shared area type and area number radios.

    Parameters:
        dataFrame: full reservoirs dataframe, used to find the available numbers
        key: unused, kept so existing callers do not need to change

    Returns:
        (area type, area number) - NO always uses number 0.
    """
    canonical = st.session_state.get(
        SELECTED_REGION_KEY, {"omrType": "EL", "omrnr": 1}
    )

    # Seed the widgets from the shared selection. This is what makes a map
    # click or a change on another page show up here, and must happen
    # before the widgets are created.
    st.session_state[AREA_TYPE_KEY] = canonical["omrType"]
    if canonical["omrType"] != "NO":
        validNumbers = sorted(
            int(n)
            for n in dataFrame.loc[
                dataFrame["omrType"] == canonical["omrType"], "omrnr"
            ].unique()
        )
        if canonical["omrnr"] in validNumbers:
            st.session_state[areaNumberKey(canonical["omrType"])] = canonical[
                "omrnr"
            ]

    areaType = st.radio(
        "Area type",
        AREA_TYPES,
        horizontal=True,
        key=AREA_TYPE_KEY,
        on_change=_onTypeChange,
        help="EL = Elspot areas, NO = Norway total, VASS = catchment areas",
    )

    if areaType == "NO":
        st.session_state[SELECTED_REGION_KEY] = {"omrType": areaType, "omrnr": 0}
        return areaType, 0

    numbers = sorted(
        int(n)
        for n in dataFrame.loc[dataFrame["omrType"] == areaType, "omrnr"].unique()
    )
    if not numbers:
        st.warning(f"No {areaType} areas found in the data.")
        return areaType, -1

    areaNr = st.radio(
        "Area number",
        numbers,
        horizontal=True,
        # include the type in the key so switching type keeps one number per type
        key=areaNumberKey(areaType),
        on_change=_onNumberChange,
        args=(areaType,),
    )

    current = {"omrType": areaType, "omrnr": areaNr}
    if current != st.session_state.get(SELECTED_REGION_KEY):
        st.session_state[SELECTED_REGION_KEY] = current
    return areaType, areaNr


def filterArea(dataFrame: pd.DataFrame, areaType: str, areaNr: int) -> pd.DataFrame:
    """Return only the rows for the chosen area type and number."""
    return dataFrame[
        (dataFrame["omrType"] == areaType) & (dataFrame["omrnr"] == areaNr)
    ].copy()
