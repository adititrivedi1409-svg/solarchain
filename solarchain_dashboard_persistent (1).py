
import streamlit as st
import pandas as pd
import hashlib
import json
from datetime import datetime
from pathlib import Path

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="SolarChain",
    page_icon="☀️",
    layout="wide"
)

st.title("☀️ SolarChain")
st.caption(
    "Blockchain-based peer-to-peer renewable energy trading — student simulation"
)

# --------------------------------------------------
# DATA STORAGE
# --------------------------------------------------

DATA_FILE = Path(__file__).with_name("solarchain_data.json")

DEFAULT_DATA = {
    "listings": [
        {"id": 1, "seller": "House A", "energy": 10.0, "price": 8.0},
        {"id": 2, "seller": "House D", "energy": 6.0, "price": 7.0},
    ],
    "transactions": [],
    "chain": [],
    "next_id": 3,
}


def load_data():
    """Read saved SolarChain data."""

    if not DATA_FILE.exists():
        return DEFAULT_DATA.copy()

    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            saved_data = json.load(file)

        data = DEFAULT_DATA.copy()
        data.update(saved_data)
        return data

    except (json.JSONDecodeError, OSError, TypeError):
        st.error(
            "The saved data file could not be read. "
            "Check solarchain_data.json."
        )
        return DEFAULT_DATA.copy()


def save_data():
    """Save listings, transactions and blockchain."""

    data = {
        "listings": st.session_state.listings,
        "transactions": st.session_state.transactions,
        "chain": st.session_state.chain,
        "next_id": st.session_state.next_id,
    }

    temp_file = DATA_FILE.with_suffix(".tmp")

    with temp_file.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    temp_file.replace(DATA_FILE)


# --------------------------------------------------
# LOAD SAVED DATA
# --------------------------------------------------

if "solarchain_loaded" not in st.session_state:

    saved = load_data()

    st.session_state.listings = saved["listings"]
    st.session_state.transactions = saved["transactions"]
    st.session_state.chain = saved["chain"]
    st.session_state.next_id = saved["next_id"]

    st.session_state.solarchain_loaded = True


# --------------------------------------------------
# CREATE BLOCK
# --------------------------------------------------

def add_block(transaction):

    previous_hash = (
        st.session_state.chain[-1]["hash"]
        if st.session_state.chain
        else "0"
    )

    block_data = {
        "block_number": len(st.session_state.chain) + 1,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "transaction": transaction,
        "previous_hash": previous_hash,
    }

    raw = json.dumps(block_data, sort_keys=True).encode()

    block_data["hash"] = hashlib.sha256(raw).hexdigest()

    st.session_state.chain.append(block_data)


# --------------------------------------------------
# BLOCKCHAIN VERIFICATION FUNCTION
# --------------------------------------------------

def verify_blockchain(chain):

    results = []

    expected_previous_hash = "0"

    for index, block in enumerate(chain):

        try:
            # Recreate the original block data
            block_data = {
                "block_number": block["block_number"],
                "time": block["time"],
                "transaction": block["transaction"],
                "previous_hash": block["previous_hash"],
            }

            # Calculate SHA-256 hash again
            raw = json.dumps(
                block_data,
                sort_keys=True
            ).encode()

            calculated_hash = hashlib.sha256(raw).hexdigest()

            # Check stored hash
            hash_valid = calculated_hash == block.get("hash")

            # Check previous block connection
            link_valid = (
                block.get("previous_hash") == expected_previous_hash
            )

            # Check block number
            number_valid = block.get("block_number") == index + 1

            # Overall result
            overall_valid = (
                hash_valid
                and link_valid
                and number_valid
            )

            results.append({
                "Block": block.get("block_number", index + 1),
                "Hash Check": "Valid" if hash_valid else "Invalid",
                "Previous Link": "Valid" if link_valid else "Invalid",
                "Block Number": "Valid" if number_valid else "Invalid",
                "Status": "VALID" if overall_valid else "TAMPERED",
            })

            expected_previous_hash = block.get("hash", "")

        except (KeyError, TypeError, ValueError):

            results.append({
                "Block": block.get("block_number", index + 1),
                "Hash Check": "Invalid",
                "Previous Link": "Invalid",
                "Block Number": "Invalid",
                "Status": "TAMPERED",
            })

            expected_previous_hash = block.get("hash", "")

    return results


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Energy Generation",
        "Marketplace",
        "Transaction History",
        "Blockchain",
    ],
)

st.sidebar.info("Demo users: House A, House B, House C, House D")
st.sidebar.caption("Saved data file: solarchain_data.json")


# ==================================================
# 1. DASHBOARD
# ==================================================

if menu == "Dashboard":

    st.subheader("Project Overview")

    total_listed = sum(
        x["energy"] for x in st.session_state.listings
    )

    total_traded = sum(
        x["Energy (kWh)"]
        for x in st.session_state.transactions
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Energy available", f"{total_listed:.1f} kWh")
    c2.metric("Energy traded", f"{total_traded:.1f} kWh")
    c3.metric("Completed trades", len(st.session_state.transactions))
    c4.metric("Blockchain blocks", len(st.session_state.chain))

    st.subheader("Available Energy")

    if st.session_state.listings:

        df = pd.DataFrame(st.session_state.listings)

        df = df.rename(
            columns={
                "seller": "Seller",
                "energy": "Energy (kWh)",
                "price": "Price (₹/kWh)",
            }
        )

        st.dataframe(
            df[["id", "Seller", "Energy (kWh)", "Price (₹/kWh)"]],
            use_container_width=True,
        )

        st.bar_chart(
            df.set_index("Seller")[["Energy (kWh)"]]
        )

    else:
        st.info("No energy listings yet. Add one from Energy Generation.")

    st.subheader("Recent Transactions")

    if st.session_state.transactions:

        st.dataframe(
            pd.DataFrame(st.session_state.transactions),
            use_container_width=True,
        )

    else:
        st.info("No trades completed yet.")


# ==================================================
# 2. ENERGY GENERATION
# ==================================================

elif menu == "Energy Generation":

    st.subheader("Calculate and List Solar Energy")

    with st.form("energy_form"):

        seller = st.selectbox(
            "Select household",
            ["House A", "House B", "House C", "House D"],
        )

        generated = st.number_input(
            "Solar energy generated (kWh)",
            min_value=0.0,
            value=20.0,
            step=1.0,
        )

        consumed = st.number_input(
            "Energy consumed (kWh)",
            min_value=0.0,
            value=10.0,
            step=1.0,
        )

        price = st.number_input(
            "Selling price per kWh (₹)",
            min_value=0.1,
            value=8.0,
            step=0.5,
        )

        submit = st.form_submit_button(
            "Calculate surplus and create listing"
        )

    if submit:

        surplus = generated - consumed

        st.metric(
            "Your energy surplus",
            f"{max(surplus, 0):.2f} kWh",
        )

        if surplus <= 0:

            st.error(
                "There is no extra energy to sell. "
                "Generated energy must be greater than consumed energy."
            )

        else:

            st.session_state.listings.append(
                {
                    "id": st.session_state.next_id,
                    "seller": seller,
                    "energy": float(surplus),
                    "price": float(price),
                }
            )

            st.session_state.next_id += 1

            save_data()

            st.success(
                f"Listing created! {surplus:.2f} kWh is now available "
                "in the marketplace and has been saved."
            )


# ==================================================
# 3. MARKETPLACE
# ==================================================

elif menu == "Marketplace":

    st.subheader("Buy Renewable Energy")

    if not st.session_state.listings:

        st.info("No energy is available at the moment.")

    else:

        buyer = st.selectbox(
            "Buyer household",
            ["House A", "House B", "House C", "House D"],
            key="buyer",
        )

        for listing in st.session_state.listings:

            with st.container(border=True):

                st.write(
                    f"**Listing #{listing['id']} — {listing['seller']}**"
                )

                a, b, c = st.columns(3)

                a.metric(
                    "Available",
                    f"{listing['energy']:.2f} kWh",
                )

                b.metric(
                    "Price",
                    f"₹{listing['price']:.2f}/kWh",
                )

                c.metric(
                    "Maximum value",
                    f"₹{listing['energy'] * listing['price']:.2f}",
                )

                if buyer == listing["seller"]:

                    st.caption("You cannot buy your own listing.")

                else:

                    quantity = st.number_input(
                        "Quantity to buy (kWh)",
                        min_value=0.1,
                        max_value=float(listing["energy"]),
                        value=min(1.0, float(listing["energy"])),
                        step=0.5,
                        key=f"qty_{listing['id']}",
                    )

                    if st.button(
                        "Buy energy",
                        key=f"buy_{listing['id']}",
                    ):

                        if 0 < quantity <= listing["energy"]:

                            amount = round(
                                quantity * listing["price"],
                                2,
                            )

                            transaction = {
                                "Buyer": buyer,
                                "Seller": listing["seller"],
                                "Energy (kWh)": round(quantity, 2),
                                "Price (₹/kWh)": listing["price"],
                                "Total (₹ demo credits)": amount,
                                "Time": datetime.now().strftime(
                                    "%Y-%m-%d %H:%M:%S"
                                ),
                            }

                            listing["energy"] = round(
                                listing["energy"] - quantity,
                                2,
                            )

                            st.session_state.transactions.append(transaction)

                            # Create a new blockchain block
                            add_block(transaction)

                            if listing["energy"] <= 0.001:

                                st.session_state.listings.remove(listing)

                            # Save all data
                            save_data()

                            st.success(
                                f"Purchase successful! Total: ₹{amount:.2f} "
                                "demo credits. Transaction and block saved."
                            )

                            st.rerun()

                        else:

                            st.error("Please enter a valid quantity.")


# ==================================================
# 4. TRANSACTION HISTORY
# ==================================================

elif menu == "Transaction History":

    st.subheader("Completed Energy Trades")

    if st.session_state.transactions:

        st.dataframe(
            pd.DataFrame(st.session_state.transactions),
            use_container_width=True,
        )

        total = sum(
            x["Energy (kWh)"]
            for x in st.session_state.transactions
        )

        st.success(
            f"Total energy traded: {total:.2f} kWh"
        )

    else:

        st.info(
            "No transactions yet. Complete a purchase in the Marketplace."
        )


# ==================================================
# 5. BLOCKCHAIN AND VERIFICATION
# ==================================================

elif menu == "Blockchain":

    st.subheader("Blockchain Transaction Records")

    st.write(
        "Each completed trade is stored in a block linked to the previous "
        "block using a SHA-256 hash."
    )

    if st.session_state.chain:

        # Display all blockchain blocks
        for block in st.session_state.chain:

            with st.expander(
                f"Block {block['block_number']} — {block['time']}"
            ):

                st.write("**Transaction:**")
                st.json(block["transaction"])

                st.write("**Previous hash:**")
                st.code(block["previous_hash"])

                st.write("**Block hash:**")
                st.code(block["hash"])

        # ------------------------------------------
        # BLOCKCHAIN VERIFICATION SECTION
        # ------------------------------------------

        st.divider()

        st.subheader("🔍 Blockchain Verification")

        st.write(
            "The system recalculates each SHA-256 hash and checks "
            "whether every block is connected to the previous block."
        )

        verification_results = verify_blockchain(
            st.session_state.chain
        )

        st.dataframe(
            pd.DataFrame(verification_results),
            use_container_width=True,
            hide_index=True,
        )

        # Display final verification result
        if verification_results and all(
            row["Status"] == "VALID"
            for row in verification_results
        ):

            st.success(
                "✅ BLOCKCHAIN IS VALID! "
                "All blocks passed verification."
            )

        else:

            st.error(
                "🚨 TAMPERING DETECTED! "
                "One or more blocks failed verification."
            )

    else:

        st.info(
            "No blockchain records yet. "
            "Make a purchase to create the first block."
        )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "Academic prototype only: energy, payments and blockchain records are "
    "simulated in this app. It does not transfer physical electricity or "
    "connect to a live Ethereum/Ganache blockchain."
)
