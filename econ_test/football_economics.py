import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import numpy as np
import pandas as pd
import math
from plotly.subplots import make_subplots

# Page configuration
st.set_page_config(
    page_title="⚽ Football Club Economics Simulator",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for football theme
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #1e3c72 0%, #2a5298 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-box {
        background: #f0f2f6;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #2a5298;
    }
    .formula-box {
        background: #e8f4f8;
        padding: 1rem;
        border-radius: 8px;
        border: 1px solid #2a5298;
        margin: 1rem 0;
    }
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #f0f2f6 0%, #ffffff 100%);
    }
</style>
""", unsafe_allow_html=True)


# Initialize session state
def initialize_session_state():
    if 'club_name' not in st.session_state:
        st.session_state.club_name = "FC Economics"
    if 'scenario_history' not in st.session_state:
        st.session_state.scenario_history = []


initialize_session_state()


# Economic calculation functions
class EconomicsCalculator:
    @staticmethod
    def calculate_demand_quantity(price, base_demand=60000, price_sensitivity=-800, demand_shifters=0):
        """Calculate quantity demanded based on price and shifters"""
        return max(0, base_demand + demand_shifters + (price_sensitivity * (50 - price)))

    @staticmethod
    def calculate_supply_quantity(price, capacity=50000, min_price=20):
        """Calculate quantity supplied (simple: available seats up to capacity)"""
        if price < min_price:
            return 0
        return min(capacity, capacity * (price / 100))  # Supply increases with price up to capacity

    @staticmethod
    def find_equilibrium(base_demand=60000, capacity=50000, demand_shifters=0, supply_shifters=0):
        """Find equilibrium price and quantity"""
        adjusted_capacity = max(10000, capacity + supply_shifters)
        adjusted_demand = base_demand + demand_shifters

        # Simple equilibrium calculation
        for price in range(10, 200):
            qd = EconomicsCalculator.calculate_demand_quantity(price, adjusted_demand, -800, 0)
            qs = min(adjusted_capacity, adjusted_capacity * (price / 100))
            if abs(qd - qs) < 1000:  # Close enough to equilibrium
                return price, min(qd, qs)
        return 50, 40000  # Default fallback

    @staticmethod
    def calculate_ped(price1, quantity1, price2, quantity2):
        """Calculate Price Elasticity of Demand using midpoint method"""
        if price1 == price2 or quantity1 == quantity2:
            return 0

        avg_price = (price1 + price2) / 2
        avg_quantity = (quantity1 + quantity2) / 2

        percent_change_price = (price2 - price1) / avg_price
        percent_change_quantity = (quantity2 - quantity1) / avg_quantity

        if percent_change_price == 0:
            return float('inf')

        return percent_change_quantity / percent_change_price

    @staticmethod
    def calculate_consumer_surplus(price, max_price=150):
        """Calculate consumer surplus (simplified triangular area)"""
        if price >= max_price:
            return 0
        quantity = EconomicsCalculator.calculate_demand_quantity(price)
        return 0.5 * (max_price - price) * quantity

    @staticmethod
    def calculate_producer_surplus(price, min_price=20):
        """Calculate producer surplus"""
        if price <= min_price:
            return 0
        quantity = EconomicsCalculator.calculate_demand_quantity(price)
        return 0.5 * (price - min_price) * quantity

    @staticmethod
    def calculate_total_revenue(price, quantity):
        """Calculate total revenue"""
        return price * quantity


# Main application
def main():
    # Header
    st.markdown(f"""
    <div class="main-header">
        <h1>⚽ {st.session_state.club_name} Economics Simulator</h1>
        <p>Learn AP Microeconomics through Football Club Management</p>
    </div>
    """, unsafe_allow_html=True)

    # Sidebar controls
    with st.sidebar:
        st.header("🎮 Club Controls")

        # Club customization
        club_name = st.text_input("Club Name", value=st.session_state.club_name)
        if club_name != st.session_state.club_name:
            st.session_state.club_name = club_name

        st.subheader("📊 Market Variables")

        # Basic market controls
        ticket_price = st.slider("Ticket Price ($)", 20, 150, 50, 5)
        stadium_capacity = st.slider("Stadium Capacity", 30000, 80000, 50000, 5000)

        st.subheader("📈 Demand Shifters")
        team_performance = st.slider("Team Performance (0-100)", 0, 100, 70, 5)
        fan_income = st.slider("Average Fan Income ($k)", 40, 100, 60, 5)
        rivalry_factor = st.selectbox("Game Type",
                                      ["Regular Game", "Rivalry Match", "Playoff Game", "Championship"])

        # Calculate demand shifters
        performance_shift = (team_performance - 50) * 200
        income_shift = (fan_income - 60) * 100
        rivalry_shifts = {"Regular Game": 0, "Rivalry Match": 5000,
                          "Playoff Game": 8000, "Championship": 12000}
        total_demand_shift = performance_shift + income_shift + rivalry_shifts[rivalry_factor]

        st.subheader("🏗️ Supply Shifters")
        stadium_renovations = st.slider("Stadium Renovation Impact", -10000, 10000, 0, 2500)

        st.subheader("🏛️ Government Interventions")
        price_control = st.selectbox("Price Controls", ["None", "Price Ceiling", "Price Floor"])
        if price_control != "None":
            control_price = st.slider("Control Price ($)", 20, 150, 60, 5)
        else:
            control_price = None

        tax_per_ticket = st.slider("Tax per Ticket ($)", 0, 20, 0, 1)

    # Main content tabs
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 Market Equilibrium", "📏 Elasticity Lab", "💰 Revenue Analysis",
        "🏛️ Government Policy", "📈 Welfare Analysis", "🏆 Club Dashboard"
    ])

    with tab1:
        st.header("Market Equilibrium Analysis")

        # Calculate current market conditions
        eq_price, eq_quantity = EconomicsCalculator.find_equilibrium(
            base_demand=60000,
            capacity=stadium_capacity,
            demand_shifters=total_demand_shift,
            supply_shifters=stadium_renovations
        )

        # Create price range for graphing
        prices = np.arange(20, 151, 1)
        demand_quantities = [EconomicsCalculator.calculate_demand_quantity(
            p, 60000, -800, total_demand_shift) for p in prices]
        supply_quantities = [min(stadium_capacity + stadium_renovations,
                                 (stadium_capacity + stadium_renovations) * (p / 100)) for p in prices]

        # Create supply and demand graph
        fig = go.Figure()

        # Demand curve
        fig.add_trace(go.Scatter(
            x=demand_quantities, y=prices,
            mode='lines', name='Demand',
            line=dict(color='blue', width=3),
            hovertemplate='Price: $%{y}<br>Quantity: %{x:,.0f}<extra></extra>'
        ))

        # Supply curve
        fig.add_trace(go.Scatter(
            x=supply_quantities, y=prices,
            mode='lines', name='Supply',
            line=dict(color='red', width=3),
            hovertemplate='Price: $%{y}<br>Quantity: %{x:,.0f}<extra></extra>'
        ))

        # Current price point
        current_qd = EconomicsCalculator.calculate_demand_quantity(
            ticket_price, 60000, -800, total_demand_shift)
        current_qs = min(stadium_capacity + stadium_renovations,
                         (stadium_capacity + stadium_renovations) * (ticket_price / 100))

        fig.add_trace(go.Scatter(
            x=[current_qd], y=[ticket_price],
            mode='markers', name='Current Demand Point',
            marker=dict(color='blue', size=10, symbol='circle')
        ))

        fig.add_trace(go.Scatter(
            x=[current_qs], y=[ticket_price],
            mode='markers', name='Current Supply Point',
            marker=dict(color='red', size=10, symbol='square')
        ))

        # Equilibrium point
        fig.add_trace(go.Scatter(
            x=[eq_quantity], y=[eq_price],
            mode='markers', name='Equilibrium',
            marker=dict(color='green', size=12, symbol='star')
        ))

        fig.update_layout(
            title=f"Supply and Demand for {st.session_state.club_name} Tickets",
            xaxis_title="Quantity of Tickets",
            yaxis_title="Price ($)",
            height=500,
            hovermode='closest'
        )

        st.plotly_chart(fig, use_container_width=True)

        # Market analysis
        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("""
            <div class="metric-box">
                <h4>Current Market</h4>
            </div>
            """, unsafe_allow_html=True)
            st.metric("Set Price", f"${ticket_price}")
            st.metric("Quantity Demanded", f"{current_qd:,.0f}")
            st.metric("Quantity Supplied", f"{current_qs:,.0f}")

            if current_qd > current_qs:
                st.error(f"Shortage: {current_qd - current_qs:,.0f} tickets")
            elif current_qs > current_qd:
                st.warning(f"Surplus: {current_qs - current_qd:,.0f} empty seats")
            else:
                st.success("Market Cleared!")

        with col2:
            st.markdown("""
            <div class="metric-box">
                <h4>Equilibrium</h4>
            </div>
            """, unsafe_allow_html=True)
            st.metric("Equilibrium Price", f"${eq_price}")
            st.metric("Equilibrium Quantity", f"{eq_quantity:,.0f}")
            st.metric("Revenue at Equilibrium", f"${eq_price * eq_quantity:,.0f}")

        with col3:
            st.markdown("""
            <div class="metric-box">
                <h4>Current Revenue</h4>
            </div>
            """, unsafe_allow_html=True)
            actual_sales = min(current_qd, current_qs)
            revenue = ticket_price * actual_sales
            st.metric("Tickets Sold", f"{actual_sales:,.0f}")
            st.metric("Total Revenue", f"${revenue:,.0f}")
            capacity_utilization = (actual_sales / (stadium_capacity + stadium_renovations)) * 100
            st.metric("Capacity Utilization", f"{capacity_utilization:.1f}%")

    with tab2:
        st.header("Elasticity Laboratory")

        # Price Elasticity of Demand
        st.subheader("📏 Price Elasticity of Demand (PED)")

        st.markdown("""
        <div class="formula-box">
            <strong>Formula:</strong> PED = (% Change in Quantity Demanded) / (% Change in Price)<br>
            <strong>Midpoint Method:</strong> PED = [(Q₂-Q₁)/((Q₂+Q₁)/2)] / [(P₂-P₁)/((P₂+P₁)/2)]
        </div>
        """, unsafe_allow_html=True)

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Price Point 1**")
            price1 = st.number_input("Price 1 ($)", 20, 150, 40, key="p1")
            quantity1 = EconomicsCalculator.calculate_demand_quantity(
                price1, 60000, -800, total_demand_shift)
            st.write(f"Quantity 1: {quantity1:,.0f}")

        with col2:
            st.write("**Price Point 2**")
            price2 = st.number_input("Price 2 ($)", 20, 150, 60, key="p2")
            quantity2 = EconomicsCalculator.calculate_demand_quantity(
                price2, 60000, -800, total_demand_shift)
            st.write(f"Quantity 2: {quantity2:,.0f}")

        # Calculate PED
        ped = EconomicsCalculator.calculate_ped(price1, quantity1, price2, quantity2)

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Price Elasticity of Demand", f"{ped:.2f}")

        with col2:
            if abs(ped) > 1:
                elasticity_type = "Elastic"
                color = "green"
            elif abs(ped) < 1:
                elasticity_type = "Inelastic"
                color = "red"
            else:
                elasticity_type = "Unit Elastic"
                color = "orange"
            st.markdown(f'<p style="color:{color}; font-weight:bold;">Demand is {elasticity_type}</p>',
                        unsafe_allow_html=True)

        with col3:
            # Total Revenue Test
            tr1 = price1 * quantity1
            tr2 = price2 * quantity2
            if price2 > price1:
                if tr2 > tr1:
                    st.success("↑ Price → ↑ Revenue (Inelastic)")
                else:
                    st.error("↑ Price → ↓ Revenue (Elastic)")
            elif price2 < price1:
                if tr2 > tr1:
                    st.success("↓ Price → ↑ Revenue (Elastic)")
                else:
                    st.error("↓ Price → ↓ Revenue (Inelastic)")

        # Elasticity interpretation
        st.subheader("🎯 Interpretation")
        if abs(ped) > 1:
            st.info("""
            **Elastic Demand**: Fans are price-sensitive. Small price changes lead to large changes in attendance.
            This is typical for regular season games where fans have many entertainment alternatives.
            """)
        elif abs(ped) < 1:
            st.info("""
            **Inelastic Demand**: Fans are loyal and less price-sensitive. Price changes have smaller effects on attendance.
            This is typical for playoff games or matches featuring star players.
            """)

        # Income Elasticity of Demand
        st.subheader("💰 Income Elasticity of Demand (YED)")

        col1, col2 = st.columns(2)
        with col1:
            income_1 = st.slider("Initial Fan Income ($k)", 40, 100, 50, key="income1")
            income_shift_1 = (income_1 - 60) * 100
            q_income_1 = EconomicsCalculator.calculate_demand_quantity(
                ticket_price, 60000, -800, income_shift_1)

        with col2:
            income_2 = st.slider("New Fan Income ($k)", 40, 100, 70, key="income2")
            income_shift_2 = (income_2 - 60) * 100
            q_income_2 = EconomicsCalculator.calculate_demand_quantity(
                ticket_price, 60000, -800, income_shift_2)

        # Calculate YED
        if income_1 != income_2 and q_income_1 != q_income_2:
            avg_income = (income_1 + income_2) / 2
            avg_q = (q_income_1 + q_income_2) / 2
            yed = ((q_income_2 - q_income_1) / avg_q) / ((income_2 - income_1) / avg_income)

            st.metric("Income Elasticity of Demand", f"{yed:.2f}")

            if yed > 1:
                st.success("Luxury Good (YED > 1): Football tickets are a luxury")
            elif yed > 0:
                st.info("Normal Good (YED > 0): Demand increases with income")
            else:
                st.warning("Inferior Good (YED < 0): Demand decreases with income")

    with tab3:
        st.header("Revenue Analysis & Optimization")

        # Total Revenue Calculation
        prices_range = np.arange(20, 151, 2)
        revenues = []
        quantities = []

        for p in prices_range:
            q = EconomicsCalculator.calculate_demand_quantity(p, 60000, -800, total_demand_shift)
            capacity_limit = stadium_capacity + stadium_renovations
            actual_q = min(q, capacity_limit)
            revenues.append(p * actual_q)
            quantities.append(actual_q)

        # Find revenue-maximizing price
        max_revenue_idx = np.argmax(revenues)
        optimal_price = prices_range[max_revenue_idx]
        max_revenue = revenues[max_revenue_idx]
        optimal_quantity = quantities[max_revenue_idx]

        # Create revenue curve
        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=prices_range, y=revenues,
            mode='lines+markers', name='Total Revenue',
            line=dict(color='green', width=3),
            hovertemplate='Price: $%{x}<br>Revenue: $%{y:,.0f}<extra></extra>'
        ))

        # Mark current revenue
        current_q = min(EconomicsCalculator.calculate_demand_quantity(
            ticket_price, 60000, -800, total_demand_shift),
            stadium_capacity + stadium_renovations)
        current_revenue = ticket_price * current_q

        fig.add_trace(go.Scatter(
            x=[ticket_price], y=[current_revenue],
            mode='markers', name='Current Revenue',
            marker=dict(color='blue', size=12, symbol='circle')
        ))

        # Mark optimal revenue
        fig.add_trace(go.Scatter(
            x=[optimal_price], y=[max_revenue],
            mode='markers', name='Revenue-Maximizing Point',
            marker=dict(color='red', size=12, symbol='star')
        ))

        fig.update_layout(
            title="Total Revenue Curve",
            xaxis_title="Ticket Price ($)",
            yaxis_title="Total Revenue ($)",
            height=400
        )

        st.plotly_chart(fig, use_container_width=True)

        # Revenue analysis
        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("#### Current Performance")
            st.metric("Current Price", f"${ticket_price}")
            st.metric("Current Revenue", f"${current_revenue:,.0f}")
            st.metric("Tickets Sold", f"{current_q:,.0f}")

        with col2:
            st.markdown("#### Revenue-Maximizing Strategy")
            st.metric("Optimal Price", f"${optimal_price}")
            st.metric("Maximum Revenue", f"${max_revenue:,.0f}")
            st.metric("Optimal Quantity", f"{optimal_quantity:,.0f}")

        with col3:
            st.markdown("#### Performance Gap")
            revenue_diff = max_revenue - current_revenue
            if revenue_diff > 0:
                st.metric("Revenue Opportunity", f"+${revenue_diff:,.0f}")
                st.success("💡 You could increase revenue!")
            else:
                st.metric("Revenue Gap", f"${revenue_diff:,.0f}")
                st.info("✅ You're at optimal revenue!")

        # Elasticity and revenue relationship
        st.subheader("📊 Elasticity-Revenue Relationship")

        if ticket_price < optimal_price:
            st.info("""
            **Below Optimal Price**: Demand is inelastic in this range. 
            Increasing price will increase total revenue.
            """)
        elif ticket_price > optimal_price:
            st.info("""
            **Above Optimal Price**: Demand is elastic in this range. 
            Decreasing price will increase total revenue.
            """)
        else:
            st.success("""
            **At Optimal Price**: Demand is unit elastic (PED = -1). 
            This maximizes total revenue.
            """)

    with tab4:
        st.header("Government Policy Analysis")

        if price_control != "None":
            st.subheader(f"📋 {price_control} Analysis")

            # Calculate market without intervention
            free_eq_price, free_eq_quantity = EconomicsCalculator.find_equilibrium(
                60000, stadium_capacity, total_demand_shift, stadium_renovations)

            # Calculate with price control
            controlled_qd = EconomicsCalculator.calculate_demand_quantity(
                control_price, 60000, -800, total_demand_shift)
            controlled_qs = min(stadium_capacity + stadium_renovations,
                                (stadium_capacity + stadium_renovations) * (control_price / 100))

            col1, col2 = st.columns(2)

            with col1:
                st.markdown("#### Free Market")
                st.metric("Equilibrium Price", f"${free_eq_price}")
                st.metric("Equilibrium Quantity", f"{free_eq_quantity:,.0f}")
                st.metric("Market Status", "Cleared")

            with col2:
                st.markdown(f"#### With {price_control}")
                st.metric("Controlled Price", f"${control_price}")
                st.metric("Quantity Demanded", f"{controlled_qd:,.0f}")
                st.metric("Quantity Supplied", f"{controlled_qs:,.0f}")

                if price_control == "Price Ceiling" and control_price < free_eq_price:
                    if controlled_qd > controlled_qs:
                        shortage = controlled_qd - controlled_qs
                        st.error(f"Shortage: {shortage:,.0f} tickets")
                        st.write("🎫 Long queues, black market, disappointed fans")

                elif price_control == "Price Floor" and control_price > free_eq_price:
                    if controlled_qs > controlled_qd:
                        surplus = controlled_qs - controlled_qd
                        st.warning(f"Surplus: {surplus:,.0f} empty seats")
                        st.write("🏟️ Empty stadium, wasted resources")

                else:
                    st.success("Price control is not binding")

            # Deadweight Loss Calculation
            if ((price_control == "Price Ceiling" and control_price < free_eq_price) or
                    (price_control == "Price Floor" and control_price > free_eq_price)):
                actual_quantity = min(controlled_qd, controlled_qs)
                dwl = 0.5 * abs(control_price - free_eq_price) * abs(free_eq_quantity - actual_quantity)

                st.subheader("⚠️ Deadweight Loss")
                st.metric("Deadweight Loss", f"${dwl:,.0f}")
                st.error(f"Society loses ${dwl:,.0f} in total welfare due to this price control")

        # Tax Analysis
        if tax_per_ticket > 0:
            st.subheader("🏛️ Tax Impact Analysis")

            # Pre-tax equilibrium
            pretax_price, pretax_quantity = EconomicsCalculator.find_equilibrium(
                60000, stadium_capacity, total_demand_shift, stadium_renovations)

            # Post-tax: consumers pay more, producers receive less
            consumer_price = pretax_price + (tax_per_ticket * 0.6)  # Assume 60% of tax borne by consumers
            producer_price = pretax_price - (tax_per_ticket * 0.4)  # 40% borne by producers

            posttax_quantity = EconomicsCalculator.calculate_demand_quantity(
                consumer_price, 60000, -800, total_demand_shift)

            col1, col2, col3 = st.columns(3)

            with col1:
                st.markdown("#### Pre-Tax")
                st.metric("Price", f"${pretax_price}")
                st.metric("Quantity", f"{pretax_quantity:,.0f}")
                st.metric("Revenue", f"${pretax_price * pretax_quantity:,.0f}")

            with col2:
                st.markdown("#### Post-Tax")
                st.metric("Consumer Price", f"${consumer_price:.0f}")
                st.metric("Producer Price", f"${producer_price:.0f}")
                st.metric("Quantity", f"{posttax_quantity:,.0f}")

            with col3:
                tax_revenue = tax_per_ticket * posttax_quantity
                dwl_tax = 0.5 * tax_per_ticket * (pretax_quantity - posttax_quantity)

                st.markdown("#### Tax Impact")
                st.metric("Tax Revenue", f"${tax_revenue:,.0f}")
                st.metric("Deadweight Loss", f"${dwl_tax:,.0f}")

                consumer_burden = (consumer_price - pretax_price) * posttax_quantity
                producer_burden = tax_revenue - consumer_burden

                st.write(f"👥 Consumer burden: ${consumer_burden:,.0f}")
                st.write(f"🏢 Producer burden: ${producer_burden:,.0f}")

    with tab5:
        st.header("Welfare Economics Analysis")

        # Calculate consumer and producer surplus
        current_price = ticket_price if tax_per_ticket == 0 else ticket_price + tax_per_ticket

        consumer_surplus = EconomicsCalculator.calculate_consumer_surplus(current_price)
        producer_surplus = EconomicsCalculator.calculate_producer_surplus(current_price)
        total_surplus = consumer_surplus + producer_surplus

        # Create welfare visualization
        prices = np.arange(20, 151, 1)
        demand_quantities = [EconomicsCalculator.calculate_demand_quantity(
            p, 60000, -800, total_demand_shift) for p in prices]
        supply_quantities = [min(stadium_capacity + stadium_renovations,
                                 (stadium_capacity + stadium_renovations) * (p / 100)) for p in prices]

        fig = go.Figure()

        # Demand curve
        fig.add_trace(go.Scatter(
            x=demand_quantities, y=prices,
            mode='lines', name='Demand',
            line=dict(color='blue', width=3)
        ))

        # Supply curve
        fig.add_trace(go.Scatter(
            x=supply_quantities, y=prices,
            mode='lines', name='Supply',
            line=dict(color='red', width=3)
        ))

        # Consumer surplus area (simplified)
        cs_x = [0] + demand_quantities[:len([p for p in prices if p >= current_price])] + [0]
        cs_y = [current_price] + [p for p in prices if p >= current_price] + [current_price]

        fig.add_trace(go.Scatter(
            x=cs_x, y=cs_y,
            fill='toself', fillcolor='rgba(0, 255, 0, 0.3)',
            mode='none', name='Consumer Surplus',
            hoverinfo='skip'
        ))

        # Producer surplus area (simplified)
        ps_quantity = EconomicsCalculator.calculate_demand_quantity(
            current_price, 60000, -800, total_demand_shift)
        ps_x = [0, ps_quantity, 0]
        ps_y = [20, current_price, 20]  # Assuming minimum cost is $20

        fig.add_trace(go.Scatter(
            x=ps_x, y=ps_y,
            fill='toself', fillcolor='rgba(255, 165, 0, 0.3)',
            mode='none', name='Producer Surplus',
            hoverinfo='skip'
        ))

        fig.update_layout(
            title="Consumer and Producer Surplus",
            xaxis_title="Quantity",
            yaxis_title="Price ($)",
            height=500
        )

        st.plotly_chart(fig, use_container_width=True)

        # Welfare metrics
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Consumer Surplus", f"${consumer_surplus:,.0f}")
            st.caption("Fan satisfaction value")

        with col2:
            st.metric("Producer Surplus", f"${producer_surplus:,.0f}")
            st.caption("Club profit from tickets")

        with col3:
            st.metric("Total Surplus", f"${total_surplus:,.0f}")
            st.caption("Total economic welfare")

        with col4:
            if tax_per_ticket > 0:
                tax_revenue = tax_per_ticket * min(
                    EconomicsCalculator.calculate_demand_quantity(
                        current_price, 60000, -800, total_demand_shift),
                    stadium_capacity + stadium_renovations
                )
                st.metric("Tax Revenue", f"${tax_revenue:,.0f}")
                st.caption("Government collection")

        # Welfare explanations
        st.subheader("📚 Understanding Welfare")

        with st.expander("What is Consumer Surplus?"):
            st.write("""
            **Consumer Surplus** represents the difference between what fans are willing to pay 
            and what they actually pay for tickets. It measures fan satisfaction.

            - High consumer surplus = Great deal for fans
            - Low consumer surplus = Fans paying close to their maximum willingness
            """)

        with st.expander("What is Producer Surplus?"):
            st.write("""
            **Producer Surplus** represents the club's profit from ticket sales - the difference 
            between the ticket price and the marginal cost of providing seats.

            - High producer surplus = Very profitable for the club
            - Low producer surplus = Club barely covering costs
            """)

        with st.expander("What is Deadweight Loss?"):
            st.write("""
            **Deadweight Loss** occurs when government interventions (price controls, taxes) 
            prevent some mutually beneficial transactions from occurring.

            It represents lost welfare that benefits neither consumers, producers, nor government.
            """)

    with tab6:
        st.header("🏆 Club Dashboard")

        # Overall club performance metrics
        current_quantity = min(
            EconomicsCalculator.calculate_demand_quantity(
                ticket_price, 60000, -800, total_demand_shift),
            stadium_capacity + stadium_renovations
        )

        total_revenue = ticket_price * current_quantity
        if tax_per_ticket > 0:
            net_revenue = (ticket_price - tax_per_ticket) * current_quantity
        else:
            net_revenue = total_revenue

        # Estimate operating costs (simplified)
        player_salaries = team_performance * 50000  # Higher performance = higher salaries
        stadium_costs = (stadium_capacity + stadium_renovations) * 0.5  # $0.5 per seat maintenance
        total_costs = player_salaries + stadium_costs + (tax_per_ticket * current_quantity)

        profit = net_revenue - total_costs

        # Key metrics display
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("💰 Total Revenue", f"${total_revenue:,.0f}")
            st.metric("📊 Net Revenue", f"${net_revenue:,.0f}")

        with col2:
            st.metric("💸 Operating Costs", f"${total_costs:,.0f}")
            st.metric("⚽ Player Salaries", f"${player_salaries:,.0f}")

        with col3:
            profit_color = "green" if profit > 0 else "red"
            st.metric("📈 Profit/Loss", f"${profit:,.0f}")
            capacity_utilization = (current_quantity / (stadium_capacity + stadium_renovations)) * 100
            st.metric("🏟️ Capacity Utilization", f"{capacity_utilization:.1f}%")

        with col4:
            st.metric("🎫 Tickets Sold", f"{current_quantity:,.0f}")
            avg_revenue_per_fan = total_revenue / current_quantity if current_quantity > 0 else 0
            st.metric("💵 Revenue per Fan", f"${avg_revenue_per_fan:.2f}")

        # Performance indicators
        st.subheader("📊 Performance Indicators")

        # Create performance radar chart
        fig = go.Figure()

        categories = ['Revenue', 'Profit', 'Fan Satisfaction', 'Capacity Usage', 'Team Performance']

        # Normalize values to 0-100 scale for radar chart
        revenue_score = min(100, (total_revenue / 4000000) * 100)  # Max expected revenue: $4M
        profit_score = max(0, min(100, ((profit + 1000000) / 2000000) * 100))  # Normalize around break-even
        fan_satisfaction = min(100, (consumer_surplus / 2000000) * 100)  # Based on consumer surplus
        capacity_score = capacity_utilization
        performance_score = team_performance

        values = [revenue_score, profit_score, fan_satisfaction, capacity_score, performance_score]

        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=categories,
            fill='toself',
            name=st.session_state.club_name,
            line_color='blue'
        ))

        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 100]
                )),
            showlegend=True,
            title="Club Performance Radar"
        )

        st.plotly_chart(fig, use_container_width=True)

        # Strategic recommendations
        st.subheader("💡 Strategic Recommendations")

        recommendations = []

        if capacity_utilization < 70:
            recommendations.append("🎯 **Low Attendance**: Consider reducing ticket prices to increase demand")

        if profit < 0:
            recommendations.append("💸 **Operating Loss**: Either increase prices or reduce costs (but watch demand)")

        if abs(ticket_price - optimal_price) > 10:
            if ticket_price < optimal_price:
                recommendations.append(
                    f"📈 **Revenue Opportunity**: Consider increasing price to ${optimal_price} for maximum revenue")
            else:
                recommendations.append(
                    f"📉 **Overpriced**: Consider reducing price to ${optimal_price} for maximum revenue")

        if team_performance < 60:
            recommendations.append("⚽ **Team Performance**: Invest in better players to increase demand")

        if consumer_surplus < 500000:
            recommendations.append(
                "😞 **Fan Satisfaction**: Fans getting poor value - consider price reduction or service improvement")

        if not recommendations:
            recommendations.append("✅ **Well Balanced**: Your club is performing well across all metrics!")

        for rec in recommendations:
            st.info(rec)

        # Historical tracking (simplified)
        if st.button("📊 Save Current Scenario"):
            scenario_data = {
                'price': ticket_price,
                'revenue': total_revenue,
                'profit': profit,
                'attendance': current_quantity,
                'team_performance': team_performance
            }
            st.session_state.scenario_history.append(scenario_data)
            st.success("Scenario saved to history!")

        if st.session_state.scenario_history:
            st.subheader("📈 Historical Performance")
            history_df = pd.DataFrame(st.session_state.scenario_history)

            fig_history = px.line(history_df,
                                  y=['revenue', 'profit'],
                                  title='Revenue and Profit Over Time',
                                  labels={'index': 'Scenario', 'value': 'Amount ($)'})
            st.plotly_chart(fig_history, use_container_width=True)

    # Educational sidebar
    with st.sidebar:
        st.markdown("---")
        st.subheader("📚 Learning Resources")

        with st.expander("Key Economic Concepts"):
            st.markdown("""
            **Supply & Demand**: Basic market forces
            - Demand: Fan willingness to buy tickets
            - Supply: Available stadium seats

            **Elasticity**: Responsiveness to price changes
            - Elastic: Sensitive to price (PED > 1)
            - Inelastic: Less sensitive (PED < 1)

            **Market Efficiency**: Optimal resource allocation
            - Consumer Surplus: Fan benefit
            - Producer Surplus: Club profit
            - Deadweight Loss: Efficiency loss
            """)

        with st.expander("Formula Quick Reference"):
            st.markdown("""
            **PED** = % Change in Quantity / % Change in Price

            **Total Revenue** = Price × Quantity

            **Consumer Surplus** = ½ × (Max Price - Market Price) × Quantity

            **Deadweight Loss** = ½ × Tax × Quantity Lost
            """)

        st.markdown("---")
        st.markdown("*Built for AP Microeconomics students* ⚽📊")


if __name__ == "__main__":
    main()