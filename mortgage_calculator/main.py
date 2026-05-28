import customtkinter as ctk

from constants import APP_HEIGHT, APP_TITLE, APP_WIDTH
from ui_tab1 import Tab1
from ui_tab2 import Tab2
from ui_tab3 import Tab3


class MortgageApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry(f"{APP_WIDTH}x{APP_HEIGHT}")
        self.minsize(1060, 700)
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self._refreshing = False
        self.app_state = {
            "province": "Manitoba",
            "city": "",
            "is_fthb": True,
            "is_new_build": False,
            "price": 500000.0,
            "down": 50000.0,
            "rate": 5.5,
            "amort": 25,
            "frequency": "Monthly",
            "income": 0.0,
            "coborrower_income": 0.0,
            "monthly_debts": 0.0,
            "heating": 150.0,
            "property_tax": 300.0,
            "condo_fee": 0.0,
        }

        self.tabview = ctk.CTkTabview(self, width=APP_WIDTH - 20, height=APP_HEIGHT - 100)
        self.tabview.pack(padx=10, pady=(10, 4), fill="both", expand=True)
        self.tabview.add("Buyer Profile")
        self.tabview.add("Mortgage")
        self.tabview.add("Costs and Schedule")

        self.tab1 = Tab1(self.tabview.tab("Buyer Profile"), self.app_state, self._on_state_change)
        self.tab2 = Tab2(self.tabview.tab("Mortgage"), self.app_state, self._on_state_change)
        self.tab3 = Tab3(self.tabview.tab("Costs and Schedule"), self.app_state, self._on_state_change)

        footer = ctk.CTkLabel(
            self,
            text=(
                "Educational estimate only. Confirm approval, taxes, rebates, and fees with "
                "a lender, lawyer/notary, or government source."
            ),
            text_color="#555555",
        )
        footer.pack(padx=12, pady=(0, 8), fill="x")
        self._on_state_change()

    def _on_state_change(self):
        if self._refreshing:
            return
        self._refreshing = True
        try:
            self.tab1.refresh()
            self.tab2.refresh()
            self.tab3.refresh()
        finally:
            self._refreshing = False


if __name__ == "__main__":
    app = MortgageApp()
    app.mainloop()
