from __future__ import annotations


def draw_payment_pie(ax, principal_payment, interest_payment, tax, heat, cmhc_monthly):
    values = [
        max(principal_payment, 0.0),
        max(interest_payment, 0.0),
        max(tax, 0.0),
        max(heat, 0.0),
        max(cmhc_monthly, 0.0),
    ]
    labels = ["Principal", "Interest", "Tax", "Heat", "CMHC"]
    colours = ["#2E86AB", "#E84855", "#3BB273", "#F18F01", "#A23B72"]
    pairs = [(label, value, colour) for label, value, colour in zip(labels, values, colours) if value > 0.01]

    ax.clear()
    if not pairs:
        ax.text(0.5, 0.5, "No payment data", ha="center", va="center")
        ax.set_axis_off()
        return

    chart_labels, chart_values, chart_colours = zip(*pairs)
    ax.pie(chart_values, labels=chart_labels, colors=chart_colours, autopct="%1.0f%%", startangle=90)
    ax.set_title("Payment Composition")


def draw_amortization_area(ax, schedule: list[dict]):
    ax.clear()
    if not schedule:
        ax.text(0.5, 0.5, "No schedule data", ha="center", va="center")
        ax.set_axis_off()
        return

    years = [row["year"] for row in schedule]
    cumulative_interest = [row["cumulative_interest"] for row in schedule]
    cumulative_principal = []
    running_principal = 0.0
    crossover = None

    for row in schedule:
        running_principal += row["principal_paid"]
        cumulative_principal.append(running_principal)
        if crossover is None and running_principal > row["cumulative_interest"]:
            crossover = row["year"]

    ax.stackplot(
        years,
        cumulative_principal,
        cumulative_interest,
        labels=["Principal", "Interest"],
        colors=["#3BB273", "#E84855"],
        alpha=0.85,
    )
    if crossover:
        ax.axvline(crossover, color="#333333", linestyle="--", linewidth=1)
    ax.set_title("Amortization Over Time")
    ax.set_xlabel("Year")
    ax.set_ylabel("Cumulative dollars")
    ax.legend(loc="upper left")

