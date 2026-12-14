import panel as pn
import holoviews as hv
import pandas as pd
from holoviews import opts

# Initialize HoloViews with the Bokeh backend
hv.extension('bokeh')

# Force Panel into Dark Mode to match the mockup aesthetic
pn.extension(theme='dark', sizing_mode="stretch_width")

# --- 1. Color Palette (From the Mockup) ---
# We define specific hex codes to recreate the "Ocean Teal" and "Growth Green" vibe
COLORS = {
    'Income': '#1E3A8A',  # Deep Blue
    'Debt Service': '#0284C7',  # Ocean Teal
    'Invest Shadow': '#064E3B',  # Dark Muted Green (Translucent in practice)
    'Principal': '#38BDF8',  # Light Blue
    'Interest': '#F43F5E',  # Sunset Red/Pink (Visualizing the "Fee")
    'Zero Balance': '#64748B',  # Neutral Slate Grey
    'Potential FV': '#10B981',  # Neon Growth Green
}


# --- 2. Financial Calculation Logic ---
def calculate_financials(monthly_payment, loan_rate, invest_rate, years):
    """Calculates both the loan breakdown and the opportunity cost."""
    months = years * 12

    # 1. The Debt Reality (Simplified Amortization Estimation)
    # How much total principal could this monthly payment support?
    r_loan_monthly = (loan_rate / 100) / 12
    if r_loan_monthly > 0:
        total_principal = monthly_payment * ((1 - (1 + r_loan_monthly) ** -months) / r_loan_monthly)
    else:
        total_principal = monthly_payment * months

    total_debt_paid = monthly_payment * months
    total_interest = total_debt_paid - total_principal

    # 2. The Investment Shadow (Future Value of an Annuity)
    r_inv_monthly = (invest_rate / 100) / 12
    if r_inv_monthly > 0:
        ghost_money_fv = monthly_payment * (((1 + r_inv_monthly) ** months - 1) / r_inv_monthly)
    else:
        ghost_money_fv = monthly_payment * months

    return total_principal, total_interest, ghost_money_fv


# --- 3. The Visualizer Engine ---
def build_sankey(monthly_payment, loan_rate, invest_rate, years):
    """Constructs the Sankey graph based on slider inputs."""

    # Fetch calculations
    principal, interest, potential_fv = calculate_financials(
        monthly_payment, loan_rate, invest_rate, years
    )

    # Define the Nodes (The "Blocks" in the diagram)
    nodes = [
        {'id': 0, 'name': 'Income', 'label': 'Monthly Cash Flow'},
        {'id': 1, 'name': 'Debt Service', 'label': 'Debt Reality'},
        {'id': 2, 'name': 'Invest Shadow', 'label': 'Investment Potential'},
        {'id': 3, 'name': 'Principal', 'label': 'Equity Built'},
        {'id': 4, 'name': 'Interest', 'label': 'Bank Profit'},
        {'id': 5, 'name': 'Zero Balance', 'label': 'Debt Free'},
        {'id': 6, 'name': 'Potential FV', 'label': 'Ghost Wealth'}
    ]
    nodes_df = pd.DataFrame(nodes)

    # Define the Edges (The "Flows" between the blocks)
    # Source -> Target : Value
    edges = [
        {'source': 0, 'target': 1, 'value': principal + interest},
        {'source': 0, 'target': 2, 'value': principal + interest},

        {'source': 1, 'target': 3, 'value': principal},
        {'source': 1, 'target': 4, 'value': interest},

        {'source': 3, 'target': 5, 'value': principal},  # Principal leads to zero balance

        {'source': 2, 'target': 6, 'value': potential_fv}  # Shadow leads to Future Value
    ]
    edges_df = pd.DataFrame(edges)

    # Map colors to the nodes based on our dictionary
    nodes_df['color'] = nodes_df['name'].map(COLORS)

    # Create HoloViews datasets
    hv_nodes = hv.Dataset(nodes_df, 'id')
    hv_edges = hv.Dataset(edges_df, ['source', 'target'])

    # Build the Sankey Plot
    sankey = hv.Sankey((hv_edges, hv_nodes), kdims=['source', 'target'], vdims=['value'])

    # Apply styling (Dark Mode, Colors, and Translucency)
    sankey.opts(
        opts.Sankey(
            width=900,
            height=500,
            node_color='color',
            edge_color=hv.dim('source').str(),  # Color edges based on source node
            cmap=nodes_df['color'].tolist(),  # Inject custom color palette
            node_alpha=0.85,
            edge_alpha=0.6,
            edge_line_alpha=0.0,
            node_width=25,
            show_values=False,
            label_position='outer',
            label_text_font_size='12pt',
            bgcolor='#0B1426',  # Deep Navy background to match mockup
            margin=(20, 20, 20, 20)
        )
    )
    return sankey


# --- 4. Dashboard UI Layout ---
# Create interactive sliders
pay_slider = pn.widgets.FloatSlider(name='Monthly Payment ($)', value=800, start=100, end=3000, step=50,
                                    bar_color='#38BDF8')
loan_rate_slider = pn.widgets.FloatSlider(name='Loan Interest Rate (%)', value=5.0, start=1.0, end=15.0, step=0.1,
                                          bar_color='#F43F5E')
inv_rate_slider = pn.widgets.FloatSlider(name='Investment Growth (CAGR %)', value=7.0, start=1.0, end=15.0, step=0.1,
                                         bar_color='#10B981')
years_slider = pn.widgets.IntSlider(name='Time Horizon (Years)', value=10, start=1, end=30, bar_color='#64748B')

# Bind the function to the sliders
interactive_plot = pn.bind(build_sankey,
                           monthly_payment=pay_slider,
                           loan_rate=loan_rate_slider,
                           invest_rate=inv_rate_slider,
                           years=years_slider)

# Build the final visual layout
# NEW CODE (Fixed)
header = pn.pane.Markdown("""
# THE OPPORTUNITY COST FLOW
Visualize the "Ghost Wealth" lost to debt servicing over time. Adjust the parameters below to see how interest rates dictate your financial reality.
""", styles={'color': 'white'})

sidebar = pn.Column(
    pay_slider,
    loan_rate_slider,
    inv_rate_slider,
    years_slider,
    margin=(20, 20, 20, 20),
    width=300
)

# Combine everything into a Template
dashboard = pn.template.FastListTemplate(
    title="Financial Visualization Concept",
    theme="dark",
    main_layout=None,
    header_background="#0B1426",  # Navy
    background_color="#0B1426",
    sidebar=[sidebar],
    main=[pn.Column(header, interactive_plot)]
)

# --- 5. Execution ---
# This line launches the local server and opens your browser
dashboard.show()