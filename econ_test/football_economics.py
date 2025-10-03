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


# Enhanced Economic calculation functions
class EconomicsCalculator:
    @staticmethod
    def calculate_demand_quantity(price, base_demand=60000, price_sensitivity=-800, demand_shifters=0):
        """Calculate quantity demanded based on price and shifters"""
        quantity = base_demand + demand_shifters + (price_sensitivity * (price - 50))
        return max(0, quantity)

    @staticmethod
    def calculate_supply_quantity(price, capacity=50000, min_price=25, supply_shifters=0):
        """Calculate quantity supplied - upward sloping supply curve with capacity constraint"""
        adjusted_capacity = max(10000, capacity + supply_shifters)

        if price < min_price:
            return 0

        # Supply curve: Qs = capacity * (price - min_price) / (100 - min_price)
        supply_ratio = (price - min_price) / (100 - min_price)
        quantity_supplied = adjusted_capacity * min(1.0, supply_ratio)

        return max(0, quantity_supplied)

    @staticmethod
    def find_equilibrium(base_demand=60000, capacity=50000, demand_shifters=0, supply_shifters=0, min_price=25):
        """Find equilibrium price and quantity using iterative approach"""
        adjusted_capacity = max(10000, capacity + supply_shifters)
        adjusted_demand_base = base_demand + demand_shifters

        best_price = 50
        smallest_gap = float('inf')

        # Search for equilibrium price
        for price in np.arange(min_price, 150, 0.5):
            qd = EconomicsCalculator.calculate_demand_quantity(price, adjusted_demand_base, -800, 0)
            qs = EconomicsCalculator.calculate_supply_quantity(price, capacity, min_price, supply_shifters)

            gap = abs(qd - qs)
            if gap < smallest_gap:
                smallest_gap = gap
                best_price = price

            # If we find exact equilibrium, use it
            if gap < 100:  # Close enough
                eq_quantity = min(qd, qs)
                return best_price, eq_quantity

        # Return best approximation
        eq_qd = EconomicsCalculator.calculate_demand_quantity(best_price, adjusted_demand_base, -800, 0)
        eq_qs = EconomicsCalculator.calculate_supply_quantity(best_price, capacity, min_price, supply_shifters)
        eq_quantity = min(eq_qd, eq_qs)

        return best_price, eq_quantity

    @staticmethod
    def calculate_market_with_interventions(base_price, base_demand=60000, capacity=50000,
                                            demand_shifters=0, supply_shifters=0,
                                            price_control=None, control_price=None, tax_per_ticket=0):
        """Calculate market outcome with government interventions"""

        # Start with base market conditions
        effective_price = base_price

        # Apply price controls
        if price_control == "Price Ceiling" and control_price is not None:
            effective_price = min(effective_price, control_price)
        elif price_control == "Price Floor" and control_price is not None:
            effective_price = max(effective_price, control_price)

        # Calculate quantities at effective price
        qd = EconomicsCalculator.calculate_demand_quantity(
            effective_price + tax_per_ticket, base_demand, -800, demand_shifters)
        qs = EconomicsCalculator.calculate_supply_quantity(
            effective_price, capacity, 25, supply_shifters)

        # Actual quantity is minimum of supply and demand
        actual_quantity = min(qd, qs)

        # Calculate consumer and producer prices with tax
        consumer_price = effective_price + tax_per_ticket
        producer_price = effective_price

        return {
            'consumer_price': consumer_price,
            'producer_price': producer_price,
            'market_price': effective_price,
            'quantity_demanded': qd,
            'quantity_supplied': qs,
            'actual_quantity': actual_quantity,
            'shortage_surplus': qd - qs,
            'tax_revenue': tax_per_ticket * actual_quantity if tax_per_ticket > 0 else 0
        }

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
    def calculate_consumer_surplus(price, max_price=150, base_demand=60000, demand_shifters=0):
        """Calculate consumer surplus (simplified triangular area)"""
        if price >= max_price:
            return 0
        quantity = EconomicsCalculator.calculate_demand_quantity(price, base_demand, -800, demand_shifters)
        return 0.5 * (max_price - price) * quantity

    @staticmethod
    def calculate_producer_surplus(price, min_price=25, capacity=50000, supply_shifters=0):
        """Calculate producer surplus"""
        if price <= min_price:
            return 0
        quantity = EconomicsCalculator.calculate_supply_quantity(price, capacity, min_price, supply_shifters)
        return 0.5 * (price - min_price) * quantity

    @staticmethod
    def calculate_deadweight_loss(free_price, free_quantity, intervention_price, intervention_quantity):
        """Calculate deadweight loss from market intervention"""
        price_diff = abs(intervention_price - free_price)
        quantity_diff = abs(intervention_quantity - free_quantity)
        return 0.5 * price_diff * quantity_diff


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
            control_price = st.slider("Control Price ($)", 25, 150, 60, 5)
        else:
            control_price = None

        tax_per_ticket = st.slider("Tax per Ticket ($)", 0, 20, 0, 1)

        # Show intervention status
        if price_control != "None" or tax_per_ticket > 0:
            st.info("🏛️ Government interventions active!")
        else:
            st.success("📈 Free market conditions")

    # Calculate market conditions with interventions
    market_result = EconomicsCalculator.calculate_market_with_interventions(
        ticket_price, 60000, stadium_capacity, total_demand_shift, stadium_renovations,
        price_control, control_price, tax_per_ticket
    )

    # Free market equilibrium for comparison
    free_eq_price, free_eq_quantity = EconomicsCalculator.find_equilibrium(
        60000, stadium_capacity, total_demand_shift, stadium_renovations, 25)

    # Main content tabs
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 Market Equilibrium", "📏 Elasticity Lab", "💰 Revenue Analysis",
        "🏛️ Government Policy", "📈 Welfare Analysis", "🏆 Club Dashboard"
    ])

    with tab1:
        st.header("Market Equilibrium Analysis")

        # Create price range for graphing
        prices = np.arange(25, 151, 2)

        # Calculate curves considering tax effects
        if tax_per_ticket > 0:
            # Demand curve shifts up by tax amount (consumers pay more)
            demand_quantities = [EconomicsCalculator.calculate_demand_quantity(
                p + tax_per_ticket, 60000, -800, total_demand_shift) for p in prices]
        else:
            demand_quantities = [EconomicsCalculator.calculate_demand_quantity(
                p, 60000, -800, total_demand_shift) for p in prices]

        supply_quantities = [EconomicsCalculator.calculate_supply_quantity(
            p, stadium_capacity, 25, stadium_renovations) for p in prices]

        # Create supply and demand graph
        fig = go.Figure()

        # Demand curve
        fig.add_trace(go.Scatter(
            x=demand_quantities, y=prices,
            mode='lines', name='Demand' if tax_per_ticket == 0 else f'Demand (with ${tax_per_ticket} tax)',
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

        # Current market point
        fig.add_trace(go.Scatter(
            x=[market_result['quantity_demanded']], y=[market_result['consumer_price']],
            mode='markers', name='Current Demand Point',
            marker=dict(color='blue', size=12, symbol='circle')
        ))

        fig.add_trace(go.Scatter(
            x=[market_result['quantity_supplied']], y=[market_result['market_price']],
            mode='markers', name='Current Supply Point',
            marker=dict(color='red', size=12, symbol='square')
        ))

        # Free market equilibrium point
        fig.add_trace(go.Scatter(
            x=[free_eq_quantity], y=[free_eq_price],
            mode='markers', name='Free Market Equilibrium',
            marker=dict(color='green', size=15, symbol='star')
        ))

        # Show price control line if active
        if price_control != "None" and control_price is not None:
            max_q = max(max(demand_quantities), max(supply_quantities))
            fig.add_shape(
                type="line",
                x0=0, y0=control_price,
                x1=max_q, y1=control_price,
                line=dict(color="orange", width=4, dash="dash"),
            )
            fig.add_annotation(
                x=max_q * 0.8, y=control_price + 3,
                text=f"{price_control}: ${control_price}",
                bgcolor="orange", bordercolor="orange"
            )

        fig.update_layout(
            title=f"Supply and Demand for {st.session_state.club_name} Tickets",
            xaxis_title="Quantity of Tickets",
            yaxis_title="Price ($)",
            height=500,
            hovermode='closest',
            xaxis=dict(range=[0, max(max(demand_quantities), max(supply_quantities)) * 1.1]),
            yaxis=dict(range=[20, 160])
        )

        st.plotly_chart(fig, use_container_width=True)

        # Market analysis with interventions
        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("""
            <div class="metric-box">
                <h4>Current Market</h4>
            </div>
            """, unsafe_allow_html=True)

            if tax_per_ticket > 0:
                st.metric("Consumer Price", f"${market_result['consumer_price']}")
                st.metric("Producer Price", f"${market_result['producer_price']}")
                st.caption(f"Tax per ticket: ${tax_per_ticket}")
            else:
                st.metric("Market Price", f"${market_result['market_price']}")

            st.metric("Quantity Demanded", f"{market_result['quantity_demanded']:,.0f}")
            st.metric("Quantity Supplied", f"{market_result['quantity_supplied']:,.0f}")

            # Show shortage/surplus
            shortage_surplus = market_result['shortage_surplus']
            if shortage_surplus > 100:
                st.error(f"Shortage: {shortage_surplus:,.0f} tickets")
                st.caption("More fans want tickets than available")
            elif shortage_surplus < -100:
                st.warning(f"Surplus: {abs(shortage_surplus):,.0f} empty seats")
                st.caption("More seats available than fans willing to buy")
            else:
                st.success("Market Cleared!")
                st.caption("Supply approximately equals demand")

        with col2:
            st.markdown("""
            <div class="metric-box">
                <h4>Free Market Baseline</h4>
            </div>
            """, unsafe_allow_html=True)
            st.metric("Equilibrium Price", f"${free_eq_price:.2f}")
            st.metric("Equilibrium Quantity", f"{free_eq_quantity:,.0f}")
            st.metric("Revenue at Equilibrium", f"${free_eq_price * free_eq_quantity:,.0f}")
            st.caption("Where supply meets demand without intervention")

        with col3:
            st.markdown("""
            <div class="metric-box">
                <h4>Actual Performance</h4>
            </div>
            """, unsafe_allow_html=True)

            actual_sales = market_result['actual_quantity']
            gross_revenue = market_result['consumer_price'] * actual_sales
            net_revenue = market_result['producer_price'] * actual_sales

            st.metric("Tickets Sold", f"{actual_sales:,.0f}")

            if tax_per_ticket > 0:
                st.metric("Gross Revenue", f"${gross_revenue:,.0f}")
                st.metric("Net Revenue (after tax)", f"${net_revenue:,.0f}")
                st.metric("Tax Revenue", f"${market_result['tax_revenue']:,.0f}")
            else:
                st.metric("Total Revenue", f"${gross_revenue:,.0f}")

            capacity_utilization = (actual_sales / (stadium_capacity + stadium_renovations)) * 100
            st.metric("Capacity Utilization", f"{capacity_utilization:.1f}%")

        # Intervention impact analysis
        if price_control != "None" or tax_per_ticket > 0:
            st.subheader("🏛️ Government Intervention Impact")

            col1, col2, col3 = st.columns(3)

            with col1:
                quantity_loss = free_eq_quantity - market_result['actual_quantity']
                st.metric("Quantity Change", f"{quantity_loss:+,.0f}")
                if quantity_loss > 0:
                    st.error("Fewer tickets sold due to intervention")
                else:
                    st.success("More tickets sold")

            with col2:
                free_revenue = free_eq_price * free_eq_quantity
                actual_revenue = market_result['producer_price'] * market_result['actual_quantity']
                revenue_change = actual_revenue - free_revenue
                st.metric("Revenue Change", f"${revenue_change:+,.0f}")
                if revenue_change < 0:
                    st.error("Revenue lost due to intervention")
                else:
                    st.success("Revenue gained")

            with col3:
                if tax_per_ticket > 0:
                    st.metric("Government Revenue", f"${market_result['tax_revenue']:,.0f}")
                    st.success("Tax revenue generated")

                # Calculate deadweight loss
                dwl = EconomicsCalculator.calculate_deadweight_loss(
                    free_eq_price, free_eq_quantity,
                    market_result['market_price'], market_result['actual_quantity']
                )
                if dwl > 0:
                    st.metric("Deadweight Loss", f"${dwl:,.0f}")
                    st.error("Economic efficiency lost")

    with tab2:
        st.header("Elasticity Laboratory")

        # Note about interventions
        if price_control != "None" or tax_per_ticket > 0:
            st.info("📝 **Note**: Elasticity calculations account for current government interventions")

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
            price1 = st.number_input("Price 1 ($)", 25, 150, 40, key="p1")
            # Apply tax if present
            effective_price1 = price1 + tax_per_ticket
            quantity1 = EconomicsCalculator.calculate_demand_quantity(
                effective_price1, 60000, -800, total_demand_shift)
            st.write(f"Effective Price (with tax): ${effective_price1}")
            st.write(f"Quantity 1: {quantity1:,.0f}")

        with col2:
            st.write("**Price Point 2**")
            price2 = st.number_input("Price 2 ($)", 25, 150, 60, key="p2")
            # Apply tax if present
            effective_price2 = price2 + tax_per_ticket
            quantity2 = EconomicsCalculator.calculate_demand_quantity(
                effective_price2, 60000, -800, total_demand_shift)
            st.write(f"Effective Price (with tax): ${effective_price2}")
            st.write(f"Quantity 2: {quantity2:,.0f}")

        # Calculate PED using effective prices
        ped = EconomicsCalculator.calculate_ped(effective_price1, quantity1, effective_price2, quantity2)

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
            # Total Revenue Test (using producer prices for revenue calculation)
            tr1 = price1 * min(quantity1, EconomicsCalculator.calculate_supply_quantity(
                price1, stadium_capacity, 25, stadium_renovations))
            tr2 = price2 * min(quantity2, EconomicsCalculator.calculate_supply_quantity(
                price2, stadium_capacity, 25, stadium_renovations))

            if effective_price2 > effective_price1:
                if tr2 > tr1:
                    st.success("↑ Price → ↑ Revenue (Inelastic)")
                else:
                    st.error("↑ Price → ↓ Revenue (Elastic)")
            elif effective_price2 < effective_price1:
                if tr2 > tr1:
                    st.success("↓ Price → ↑ Revenue (Elastic)")
                else:
                    st.error("↓ Price → ↓ Revenue (Inelastic)")

        # Show detailed calculation
        if effective_price1 != effective_price2:
            st.subheader("📊 Step-by-Step Calculation")

            avg_price = (effective_price1 + effective_price2) / 2
            avg_quantity = (quantity1 + quantity2) / 2
            percent_change_price = ((effective_price2 - effective_price1) / avg_price) * 100
            percent_change_quantity = ((quantity2 - quantity1) / avg_quantity) * 100

            col1, col2 = st.columns(2)
            with col1:
                st.write("**Price Changes:**")
                st.write(f"Effective Price 1: ${effective_price1}")
                st.write(f"Effective Price 2: ${effective_price2}")
                st.write(f"Average Price: ${avg_price:.2f}")
                st.write(f"% Change in Price: {percent_change_price:.2f}%")
                if tax_per_ticket > 0:
                    st.caption(f"(Including ${tax_per_ticket} tax per ticket)")

            with col2:
                st.write("**Quantity Changes:**")
                st.write(f"Quantity 1: {quantity1:,.0f}")
                st.write(f"Quantity 2: {quantity2:,.0f}")
                st.write(f"Average Quantity: {avg_quantity:,.0f}")
                st.write(f"% Change in Quantity: {percent_change_quantity:.2f}%")

            st.write(f"**PED = {percent_change_quantity:.2f}% ÷ {percent_change_price:.2f}% = {ped:.2f}**")

        # Rest of the elasticity analysis remains the same...
        # (Income elasticity section continues as before)

    with tab3:
        st.header("Revenue Analysis & Optimization")

        # Note about interventions
        if price_control != "None" or tax_per_ticket > 0:
            st.warning("⚠️ **Government interventions are active** - Revenue analysis reflects current policies")

        # Total Revenue Calculation considering interventions
        prices_range = np.arange(25, 151, 2)
        revenues = []
        net_revenues = []
        quantities = []
        tax_revenues = []

        for p in prices_range:
            # Apply price controls
            effective_price = p
            if price_control == "Price Ceiling" and control_price is not None:
                effective_price = min(effective_price, control_price)
            elif price_control == "Price Floor" and control_price is not None:
                effective_price = max(effective_price, control_price)

            # Calculate with tax effects
            consumer_price = effective_price + tax_per_ticket
            qd = EconomicsCalculator.calculate_demand_quantity(consumer_price, 60000, -800, total_demand_shift)
            qs = EconomicsCalculator.calculate_supply_quantity(effective_price, stadium_capacity, 25,
                                                               stadium_renovations)
            actual_q = min(qd, qs)

            gross_revenue = consumer_price * actual_q
            net_revenue = effective_price * actual_q  # What club actually receives
            tax_revenue = tax_per_ticket * actual_q

            revenues.append(gross_revenue)
            net_revenues.append(net_revenue)
            tax_revenues.append(tax_revenue)
            quantities.append(actual_q)

        # Find revenue-maximizing price
        if tax_per_ticket > 0:
            max_revenue_idx = np.argmax(net_revenues)  # Optimize net revenue for club
            max_revenue = net_revenues[max_revenue_idx]
            revenue_type = "Net Revenue"
        else:
            max_revenue_idx = np.argmax(revenues)
            max_revenue = revenues[max_revenue_idx]
            revenue_type = "Total Revenue"

        optimal_price = prices_range[max_revenue_idx]
        optimal_quantity = quantities[max_revenue_idx]

        # Create revenue curve
        fig = go.Figure()

        if tax_per_ticket > 0:
            # Show both gross and net revenue
            fig.add_trace(go.Scatter(
                x=prices_range, y=revenues,
                mode='lines', name='Gross Revenue (Consumer Pays)',
                line=dict(color='lightgreen', width=2),
                hovertemplate='Price: $%{x}<br>Gross Revenue: $%{y:,.0f}<extra></extra>'
            ))

            fig.add_trace(go.Scatter(
                x=prices_range, y=net_revenues,
                mode='lines+markers', name='Net Revenue (Club Receives)',
                line=dict(color='green', width=3),
                hovertemplate='Price: $%{x}<br>Net Revenue: $%{y:,.0f}<extra></extra>'
            ))

            fig.add_trace(go.Scatter(
                x=prices_range, y=tax_revenues,
                mode='lines', name='Tax Revenue (Government)',
                line=dict(color='orange', width=2, dash='dash'),
                hovertemplate='Price: $%{x}<br>Tax Revenue: $%{y:,.0f}<extra></extra>'
            ))
        else:
            fig.add_trace(go.Scatter(
                x=prices_range, y=revenues,
                mode='lines+markers', name='Total Revenue',
                line=dict(color='green', width=3),
                hovertemplate='Price: $%{x}<br>Revenue: $%{y:,.0f}<extra></extra>'
            ))

        # Mark current revenue
        current_result = EconomicsCalculator.calculate_market_with_interventions(
            ticket_price, 60000, stadium_capacity, total_demand_shift, stadium_renovations,
            price_control, control_price, tax_per_ticket
        )

        current_gross_revenue = current_result['consumer_price'] * current_result['actual_quantity']
        current_net_revenue = current_result['producer_price'] * current_result['actual_quantity']

        fig.add_trace(go.Scatter(
            x=[ticket_price], y=[current_net_revenue if tax_per_ticket > 0 else current_gross_revenue],
            mode='markers', name='Current Revenue',
            marker=dict(color='blue', size=12, symbol='circle')
        ))

        # Mark optimal revenue
        fig.add_trace(go.Scatter(
            x=[optimal_price], y=[max_revenue],
            mode='markers', name=f'{revenue_type}-Maximizing Point',
            marker=dict(color='red', size=12, symbol='star')
        ))

        fig.update_layout(
            title=f"Revenue Curve {' (with Tax Effects)' if tax_per_ticket > 0 else ''}",
            xaxis_title="Ticket Price ($)",
            yaxis_title="Revenue ($)",
            height=400
        )

        st.plotly_chart(fig, use_container_width=True)

        # Revenue analysis
        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("#### Current Performance")
            st.metric("Current Price", f"${ticket_price}")
            if tax_per_ticket > 0:
                st.metric("Gross Revenue", f"${current_gross_revenue:,.0f}")
                st.metric("Net Revenue", f"${current_net_revenue:,.0f}")
                st.metric("Tax Payment", f"${current_result['tax_revenue']:,.0f}")
            else:
                st.metric("Total Revenue", f"${current_gross_revenue:,.0f}")
            st.metric("Tickets Sold", f"{current_result['actual_quantity']:,.0f}")

        with col2:
            st.markdown("#### Revenue-Maximizing Strategy")
            st.metric("Optimal Price", f"${optimal_price}")
            st.metric(f"Maximum {revenue_type}", f"${max_revenue:,.0f}")
            st.metric("Optimal Quantity", f"{optimal_quantity:,.0f}")

        with col3:
            st.markdown("#### Performance Gap")
            current_target_revenue = current_net_revenue if tax_per_ticket > 0 else current_gross_revenue
            revenue_diff = max_revenue - current_target_revenue
            if revenue_diff > 0:
                st.metric("Revenue Opportunity", f"+${revenue_diff:,.0f}")
                percentage_gain = (revenue_diff / current_target_revenue) * 100 if current_target_revenue > 0 else 0
                st.caption(f"{percentage_gain:.1f}% potential increase")
                st.success("💡 You could increase revenue!")
            else:
                st.metric("Revenue Gap", f"${revenue_diff:,.0f}")
                st.info("✅ You're at optimal revenue!")

        # Show impact of government interventions on revenue optimization
        if price_control != "None" or tax_per_ticket > 0:
            st.subheader("🏛️ Government Intervention Impact on Revenue")

            # Calculate free market optimal revenue for comparison
            free_prices = np.arange(25, 151, 2)
            free_revenues = []
            for p in free_prices:
                qd = EconomicsCalculator.calculate_demand_quantity(p, 60000, -800, total_demand_shift)
                qs = EconomicsCalculator.calculate_supply_quantity(p, stadium_capacity, 25, stadium_renovations)
                actual_q = min(qd, qs)
                free_revenues.append(p * actual_q)

            free_max_revenue_idx = np.argmax(free_revenues)
            free_optimal_price = free_prices[free_max_revenue_idx]
            free_max_revenue = free_revenues[free_max_revenue_idx]

            col1, col2 = st.columns(2)
            with col1:
                st.metric("Free Market Optimal Price", f"${free_optimal_price}")
                st.metric("Free Market Max Revenue", f"${free_max_revenue:,.0f}")

            with col2:
                st.metric("Current Optimal Price", f"${optimal_price}")
                st.metric(f"Current Max {revenue_type}", f"${max_revenue:,.0f}")

                revenue_impact = max_revenue - free_max_revenue
                st.metric("Intervention Impact", f"${revenue_impact:+,.0f}")
                if revenue_impact < 0:
                    st.error("Government intervention reduces optimal revenue")
                else:
                    st.success("Government intervention increases revenue")

    with tab4:
        st.header("Government Policy Analysis")

        # Enhanced policy analysis showing current effects
        if price_control == "None" and tax_per_ticket == 0:
            st.info("🆓 **Free Market Conditions** - No government interventions currently active")

            col1, col2 = st.columns(2)
            with col1:
                st.subheader("Current Free Market")
                st.metric("Equilibrium Price", f"${free_eq_price:.2f}")
                st.metric("Equilibrium Quantity", f"{free_eq_quantity:,.0f}")
                st.metric("Total Revenue", f"${free_eq_price * free_eq_quantity:,.0f}")

            with col2:
                st.subheader("Market Efficiency")
                cs_free = EconomicsCalculator.calculate_consumer_surplus(free_eq_price, 150, 60000, total_demand_shift)
                ps_free = EconomicsCalculator.calculate_producer_surplus(free_eq_price, 25, stadium_capacity,
                                                                         stadium_renovations)
                st.metric("Consumer Surplus", f"${cs_free:,.0f}")
                st.metric("Producer Surplus", f"${ps_free:,.0f}")
                st.metric("Total Welfare", f"${cs_free + ps_free:,.0f}")
                st.success("✅ Allocatively efficient!")

        else:
            st.warning(
                f"🏛️ **Active Interventions**: {price_control if price_control != 'None' else ''}{' & ' if price_control != 'None' and tax_per_ticket > 0 else ''}{'Tax' if tax_per_ticket > 0 else ''}")

            # Detailed intervention analysis
            if price_control != "None":
                st.subheader(f"📋 {price_control} Analysis")

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.markdown("#### Free Market")
                    st.metric("Equilibrium Price", f"${free_eq_price:.2f}")
                    st.metric("Equilibrium Quantity", f"{free_eq_quantity:,.0f}")
                    st.metric("Market Status", "Cleared")

                with col2:
                    st.markdown(f"#### With {price_control}")
                    st.metric("Controlled Price", f"${control_price}")
                    st.metric("Quantity Demanded", f"{market_result['quantity_demanded']:,.0f}")
                    st.metric("Quantity Supplied", f"{market_result['quantity_supplied']:,.0f}")

                    # Determine if price control is binding
                    is_binding = False
                    if price_control == "Price Ceiling" and control_price < free_eq_price:
                        is_binding = True
                        if market_result['quantity_demanded'] > market_result['quantity_supplied']:
                            shortage = market_result['quantity_demanded'] - market_result['quantity_supplied']
                            st.error(f"Shortage: {shortage:,.0f} tickets")
                            st.write("🎫 Long queues, disappointed fans")
                    elif price_control == "Price Floor" and control_price > free_eq_price:
                        is_binding = True
                        if market_result['quantity_supplied'] > market_result['quantity_demanded']:
                            surplus = market_result['quantity_supplied'] - market_result['quantity_demanded']
                            st.warning(f"Surplus: {surplus:,.0f} empty seats")
                            st.write("🏟️ Underutilized stadium")

                    if not is_binding:
                        st.success("Price control is not binding")
                        st.write("Market operates at equilibrium")

                with col3:
                    st.markdown("#### Impact")
                    quantity_change = market_result['actual_quantity'] - free_eq_quantity
                    st.metric("Quantity Change", f"{quantity_change:+,.0f}")

                    # Calculate deadweight loss
                    if is_binding:
                        dwl = EconomicsCalculator.calculate_deadweight_loss(
                            free_eq_price, free_eq_quantity,
                            control_price, market_result['actual_quantity']
                        )
                        st.metric("Deadweight Loss", f"${dwl:,.0f}")
                        st.error("Economic efficiency lost")
                    else:
                        st.metric("Deadweight Loss", "$0")
                        st.success("No efficiency loss")

            if tax_per_ticket > 0:
                st.subheader("🏛️ Tax Impact Analysis")

                # Calculate pre-tax vs post-tax
                pre_tax_result = EconomicsCalculator.calculate_market_with_interventions(
                    ticket_price, 60000, stadium_capacity, total_demand_shift, stadium_renovations,
                    price_control, control_price, 0  # No tax
                )

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.markdown("#### Without Tax")
                    st.metric("Market Price", f"${pre_tax_result['market_price']:.2f}")
                    st.metric("Quantity", f"{pre_tax_result['actual_quantity']:,.0f}")
                    pre_tax_cs = EconomicsCalculator.calculate_consumer_surplus(
                        pre_tax_result['market_price'], 150, 60000, total_demand_shift)
                    pre_tax_ps = EconomicsCalculator.calculate_producer_surplus(
                        pre_tax_result['market_price'], 25, stadium_capacity, stadium_renovations)
                    st.metric("Consumer Surplus", f"${pre_tax_cs:,.0f}")
                    st.metric("Producer Surplus", f"${pre_tax_ps:,.0f}")

                with col2:
                    st.markdown("#### With Tax")
                    st.metric("Consumer Price", f"${market_result['consumer_price']:.2f}")
                    st.metric("Producer Price", f"${market_result['producer_price']:.2f}")
                    st.metric("Quantity", f"{market_result['actual_quantity']:,.0f}")

                    post_tax_cs = EconomicsCalculator.calculate_consumer_surplus(
                        market_result['consumer_price'], 150, 60000, total_demand_shift)
                    post_tax_ps = EconomicsCalculator.calculate_producer_surplus(
                        market_result['producer_price'], 25, stadium_capacity, stadium_renovations)
                    st.metric("Consumer Surplus", f"${post_tax_cs:,.0f}")
                    st.metric("Producer Surplus", f"${post_tax_ps:,.0f}")

                with col3:
                    st.markdown("#### Tax Effects")
                    st.metric("Tax Revenue", f"${market_result['tax_revenue']:,.0f}")

                    # Tax burden analysis
                    consumer_burden = (market_result['consumer_price'] - pre_tax_result['market_price']) * \
                                      market_result['actual_quantity']
                    producer_burden = market_result['tax_revenue'] - consumer_burden

                    st.metric("Consumer Tax Burden", f"${consumer_burden:,.0f}")
                    st.metric("Producer Tax Burden", f"${producer_burden:,.0f}")

                    # Deadweight loss from tax
                    tax_dwl = EconomicsCalculator.calculate_deadweight_loss(
                        pre_tax_result['market_price'], pre_tax_result['actual_quantity'],
                        market_result['consumer_price'], market_result['actual_quantity']
                    )
                    st.metric("Deadweight Loss", f"${tax_dwl:,.0f}")

                # Tax incidence explanation
                st.subheader("📊 Tax Incidence Analysis")

                if market_result['tax_revenue'] > 0:
                    consumer_share = (consumer_burden / market_result['tax_revenue']) * 100
                    producer_share = (producer_burden / market_result['tax_revenue']) * 100

                    col1, col2 = st.columns(2)

                    with col1:
                        st.write("**Tax Burden Distribution:**")
                        st.write(f"• Consumers bear: {consumer_share:.1f}% of total tax")
                        st.write(f"• Producers bear: {producer_share:.1f}% of total tax")
                        st.write(f"• Tax per ticket: ${tax_per_ticket}")

                        consumer_burden_per_ticket = consumer_burden / market_result['actual_quantity'] if \
                        market_result['actual_quantity'] > 0 else 0
                        producer_burden_per_ticket = producer_burden / market_result['actual_quantity'] if \
                        market_result['actual_quantity'] > 0 else 0
                        st.write(f"• Consumers pay: ${consumer_burden_per_ticket:.2f} extra per ticket")
                        st.write(f"• Producers receive: ${producer_burden_per_ticket:.2f} less per ticket")

                    with col2:
                        if consumer_share > producer_share:
                            st.info("**Consumers bear more of the tax burden**")
                            st.write(
                                "This suggests demand is more inelastic than supply - fans are less responsive to price changes than the club is to cost changes.")
                        elif producer_share > consumer_share:
                            st.info("**Producers bear more of the tax burden**")
                            st.write(
                                "This suggests supply is more inelastic than demand - the club is less responsive to price changes than fans are.")
                        else:
                            st.info("**Tax burden is equally shared**")
                            st.write("Demand and supply have similar elasticities.")

        # Policy recommendation system
        st.subheader("🎯 Policy Recommendations")

        recommendations = []

        # Analyze current policy effectiveness
        if price_control == "Price Ceiling":
            if control_price < free_eq_price:
                shortage = market_result['quantity_demanded'] - market_result['quantity_supplied']
                if shortage > 1000:
                    recommendations.append({
                        "type": "error",
                        "message": f"Price ceiling creates significant shortage ({shortage:,.0f} tickets). Consider raising ceiling price or removing control."
                    })
                recommendations.append({
                    "type": "info",
                    "message": "Price ceiling achieves affordability goal but creates market inefficiency."
                })
            else:
                recommendations.append({
                    "type": "success",
                    "message": "Price ceiling is set above equilibrium - no market distortion."
                })

        elif price_control == "Price Floor":
            if control_price > free_eq_price:
                surplus = market_result['quantity_supplied'] - market_result['quantity_demanded']
                if surplus > 1000:
                    recommendations.append({
                        "type": "warning",
                        "message": f"Price floor creates significant surplus ({surplus:,.0f} empty seats). Consider lowering floor price."
                    })
                recommendations.append({
                    "type": "info",
                    "message": "Price floor supports club revenue but reduces attendance."
                })
            else:
                recommendations.append({
                    "type": "success",
                    "message": "Price floor is set below equilibrium - no market distortion."
                })

        if tax_per_ticket > 0:
            tax_efficiency = (market_result['tax_revenue'] / (market_result['tax_revenue'] + tax_dwl)) * 100 if (
                                                                                                                            market_result[
                                                                                                                                'tax_revenue'] + tax_dwl) > 0 else 0
            if tax_efficiency > 80:
                recommendations.append({
                    "type": "success",
                    "message": f"Tax is relatively efficient ({tax_efficiency:.1f}% of potential welfare collected as revenue)."
                })
            elif tax_efficiency > 60:
                recommendations.append({
                    "type": "warning",
                    "message": f"Tax creates moderate inefficiency ({tax_efficiency:.1f}% efficiency). Consider reducing tax rate."
                })
            else:
                recommendations.append({
                    "type": "error",
                    "message": f"Tax is highly inefficient ({tax_efficiency:.1f}% efficiency). Significant deadweight loss."
                })

        # Display recommendations
        for rec in recommendations:
            if rec["type"] == "success":
                st.success(f"✅ {rec['message']}")
            elif rec["type"] == "warning":
                st.warning(f"⚠️ {rec['message']}")
            elif rec["type"] == "error":
                st.error(f"❌ {rec['message']}")
            else:
                st.info(f"ℹ️ {rec['message']}")

    # Continue with tabs 5 and 6 (Welfare Analysis and Club Dashboard)
    # They will automatically use the market_result data which includes all interventions

    with tab5:
        st.header("Welfare Economics Analysis")

        # Calculate welfare with current interventions
        consumer_surplus = EconomicsCalculator.calculate_consumer_surplus(
            market_result['consumer_price'], 150, 60000, total_demand_shift)
        producer_surplus = EconomicsCalculator.calculate_producer_surplus(
            market_result['producer_price'], 25, stadium_capacity, stadium_renovations)
        total_surplus = consumer_surplus + producer_surplus

        # Government revenue from tax
        government_revenue = market_result['tax_revenue']

        # Compare to free market welfare
        free_cs = EconomicsCalculator.calculate_consumer_surplus(free_eq_price, 150, 60000, total_demand_shift)
        free_ps = EconomicsCalculator.calculate_producer_surplus(free_eq_price, 25, stadium_capacity,
                                                                 stadium_renovations)
        free_total = free_cs + free_ps

        # Calculate deadweight loss
        deadweight_loss = free_total - total_surplus

        # Create welfare visualization (enhanced for interventions)
        prices = np.arange(25, 151, 1)
        if tax_per_ticket > 0:
            demand_quantities = [EconomicsCalculator.calculate_demand_quantity(
                p + tax_per_ticket, 60000, -800, total_demand_shift) for p in prices]
        else:
            demand_quantities = [EconomicsCalculator.calculate_demand_quantity(
                p, 60000, -800, total_demand_shift) for p in prices]

        supply_quantities = [EconomicsCalculator.calculate_supply_quantity(
            p, stadium_capacity, 25, stadium_renovations) for p in prices]

        fig = go.Figure()

        # Demand and supply curves
        fig.add_trace(go.Scatter(
            x=demand_quantities, y=prices,
            mode='lines', name='Demand' + (' (with tax)' if tax_per_ticket > 0 else ''),
            line=dict(color='blue', width=3)
        ))

        fig.add_trace(go.Scatter(
            x=supply_quantities, y=prices,
            mode='lines', name='Supply',
            line=dict(color='red', width=3)
        ))

        # Welfare areas
        current_quantity = market_result['actual_quantity']

        # Consumer surplus area
        max_demand_price = 150
        cs_x = [0, current_quantity, 0]
        cs_y = [market_result['consumer_price'], market_result['consumer_price'], max_demand_price]

        fig.add_trace(go.Scatter(
            x=cs_x, y=cs_y,
            fill='toself', fillcolor='rgba(0, 255, 0, 0.3)',
            mode='lines', name='Consumer Surplus',
            line=dict(color='green'),
            hoverinfo='name'
        ))

        # Producer surplus area
        min_supply_price = 25
        ps_x = [0, current_quantity, 0]
        ps_y = [market_result['producer_price'], market_result['producer_price'], min_supply_price]

        fig.add_trace(go.Scatter(
            x=ps_x, y=ps_y,
            fill='toself', fillcolor='rgba(255, 165, 0, 0.3)',
            mode='lines', name='Producer Surplus',
            line=dict(color='orange'),
            hoverinfo='name'
        ))

        # Deadweight loss area (if exists)
        if deadweight_loss > 1000:  # Only show if significant
            # Simplified DWL triangle between current quantity and free market quantity
            dwl_x = [current_quantity, free_eq_quantity, current_quantity]
            dwl_y = [market_result['consumer_price'], free_eq_price, market_result['producer_price']]

            fig.add_trace(go.Scatter(
                x=dwl_x, y=dwl_y,
                fill='toself', fillcolor='rgba(128, 128, 128, 0.5)',
                mode='lines', name='Deadweight Loss',
                line=dict(color='gray', dash='dash'),
                hoverinfo='name'
            ))

        # Market points
        fig.add_trace(go.Scatter(
            x=[current_quantity], y=[market_result['consumer_price']],
            mode='markers', name='Current Market (Consumer)',
            marker=dict(color='blue', size=12, symbol='circle')
        ))

        fig.add_trace(go.Scatter(
            x=[current_quantity], y=[market_result['producer_price']],
            mode='markers', name='Current Market (Producer)',
            marker=dict(color='red', size=12, symbol='square')
        ))

        fig.add_trace(go.Scatter(
            x=[free_eq_quantity], y=[free_eq_price],
            mode='markers', name='Free Market Equilibrium',
            marker=dict(color='green', size=15, symbol='star')
        ))

        fig.update_layout(
            title="Welfare Analysis with Government Interventions",
            xaxis_title="Quantity",
            yaxis_title="Price ($)",
            height=500,
            xaxis=dict(range=[0, max(max(demand_quantities), max(supply_quantities)) * 1.1]),
            yaxis=dict(range=[20, 160])
        )

        st.plotly_chart(fig, use_container_width=True)

        # Welfare metrics comparison
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Consumer Surplus", f"${consumer_surplus:,.0f}",
                      f"{consumer_surplus - free_cs:+,.0f}" if price_control != "None" or tax_per_ticket > 0 else None)
            st.caption("Fan satisfaction value")

        with col2:
            st.metric("Producer Surplus", f"${producer_surplus:,.0f}",
                      f"{producer_surplus - free_ps:+,.0f}" if price_control != "None" or tax_per_ticket > 0 else None)
            st.caption("Club profit from tickets")

        with col3:
            st.metric("Total Private Surplus", f"${total_surplus:,.0f}",
                      f"{total_surplus - free_total:+,.0f}" if price_control != "None" or tax_per_ticket > 0 else None)
            st.caption("Combined consumer + producer")

        with col4:
            if government_revenue > 0:
                st.metric("Government Revenue", f"${government_revenue:,.0f}")
                st.caption("Tax collection")
                total_social_welfare = total_surplus + government_revenue
                st.metric("Total Social Welfare", f"${total_social_welfare:,.0f}")
            else:
                st.metric("Total Social Welfare", f"${total_surplus:,.0f}")
                st.caption("Maximum possible welfare")

        # Efficiency analysis
        st.subheader("🎯 Efficiency Analysis")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("#### Current Market")
            st.metric("Total Welfare", f"${total_surplus + government_revenue:,.0f}")
            st.metric("Quantity Transacted", f"{current_quantity:,.0f}")
            if deadweight_loss > 0:
                efficiency_ratio = ((total_surplus + government_revenue) / free_total) * 100
                st.metric("Efficiency Ratio", f"{efficiency_ratio:.1f}%")

        with col2:
            st.markdown("#### Free Market Optimum")
            st.metric("Optimal Welfare", f"${free_total:,.0f}")
            st.metric("Optimal Quantity", f"{free_eq_quantity:,.0f}")
            st.metric("Efficiency Ratio", "100.0%")

        with col3:
            st.markdown("#### Welfare Impact")
            if deadweight_loss > 0:
                st.metric("Deadweight Loss", f"${deadweight_loss:,.0f}")
                st.error("Market is inefficient")

                # Show sources of inefficiency
                if price_control != "None":
                    st.caption("DWL from price control")
                if tax_per_ticket > 0:
                    st.caption("DWL from taxation")
            else:
                st.metric("Deadweight Loss", "$0")
                st.success("Market is efficient")

            quantity_loss = free_eq_quantity - current_quantity
            st.metric("Quantity Loss", f"{quantity_loss:+,.0f}")

        # Policy impact summary
        if price_control != "None" or tax_per_ticket > 0:
            st.subheader("📊 Policy Impact Summary")

            # Create before/after comparison
            comparison_data = {
                'Metric': ['Consumer Surplus', 'Producer Surplus', 'Government Revenue', 'Total Welfare',
                           'Deadweight Loss'],
                'Free Market': [f"${free_cs:,.0f}", f"${free_ps:,.0f}", "$0", f"${free_total:,.0f}", "$0"],
                'With Intervention': [f"${consumer_surplus:,.0f}", f"${producer_surplus:,.0f}",
                                      f"${government_revenue:,.0f}", f"${total_surplus + government_revenue:,.0f}",
                                      f"${deadweight_loss:,.0f}"],
                'Change': [f"${consumer_surplus - free_cs:+,.0f}", f"${producer_surplus - free_ps:+,.0f}",
                           f"${government_revenue:+,.0f}",
                           f"${(total_surplus + government_revenue) - free_total:+,.0f}",
                           f"${deadweight_loss:+,.0f}"]
            }

            df_comparison = pd.DataFrame(comparison_data)
            st.table(df_comparison)

            # Winners and losers analysis
            col1, col2 = st.columns(2)

            with col1:
                st.subheader("👥 Winners and Losers")
                if consumer_surplus > free_cs:
                    st.success("🎯 **Consumers WIN**: Better off with intervention")
                elif consumer_surplus < free_cs:
                    st.error("🎯 **Consumers LOSE**: Worse off with intervention")
                else:
                    st.info("🎯 **Consumers NEUTRAL**: No change")

                if producer_surplus > free_ps:
                    st.success("🏢 **Producers WIN**: Better off with intervention")
                elif producer_surplus < free_ps:
                    st.error("🏢 **Producers LOSE**: Worse off with intervention")
                else:
                    st.info("🏢 **Producers NEUTRAL**: No change")

                if government_revenue > 0:
                    st.success("🏛️ **Government WINS**: Collects tax revenue")

            with col2:
                st.subheader("⚖️ Overall Assessment")
                net_welfare_change = (total_surplus + government_revenue) - free_total

                if net_welfare_change > 0:
                    st.success(f"📈 **Net Welfare Gain**: ${net_welfare_change:,.0f}")
                    st.write("Society is better off overall")
                elif net_welfare_change < 0:
                    st.error(f"📉 **Net Welfare Loss**: ${abs(net_welfare_change):,.0f}")
                    st.write("Society is worse off overall")
                else:
                    st.info("⚖️ **Welfare Neutral**: No net change")

                # Equity vs efficiency trade-off
                if deadweight_loss > 0 and consumer_surplus > free_cs:
                    st.warning("⚖️ **Equity-Efficiency Trade-off**: Redistribution creates inefficiency")
                elif deadweight_loss > 0:
                    st.error("❌ **Pure Inefficiency**: Intervention reduces welfare without clear benefit")

    with tab6:
        st.header("🏆 Club Dashboard")

        # Use market_result which includes all interventions
        total_revenue = market_result['consumer_price'] * market_result['actual_quantity']
        net_revenue = market_result['producer_price'] * market_result['actual_quantity']
        tax_paid = market_result['tax_revenue']

        # Estimate operating costs (more realistic)
        player_salaries = team_performance * 50000
        stadium_costs = (stadium_capacity + stadium_renovations) * 0.8
        staff_costs = 200000
        total_costs = player_salaries + stadium_costs + staff_costs

        profit = net_revenue - total_costs

        # Key Performance Metrics (updated to reflect interventions)
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.markdown("#### 💰 Revenue")
            if tax_per_ticket > 0:
                st.metric("Gross Revenue", f"${total_revenue:,.0f}")
                st.metric("Net Revenue (After Tax)", f"${net_revenue:,.0f}")
                st.metric("Tax Paid", f"${tax_paid:,.0f}")
            else:
                st.metric("Total Revenue", f"${total_revenue:,.0f}")

            # Revenue per seat
            revenue_per_seat = total_revenue / (stadium_capacity + stadium_renovations)
            st.metric("Revenue per Seat", f"${revenue_per_seat:.2f}")

        with col2:
            st.markdown("#### 💸 Costs")
            st.metric("Total Operating Costs", f"${total_costs:,.0f}")
            st.metric("Player Salaries", f"${player_salaries:,.0f}")
            st.metric("Stadium & Staff", f"${stadium_costs + staff_costs:,.0f}")

        with col3:
            st.markdown("#### 📊 Performance")
            st.metric("Net Profit/Loss", f"${profit:,.0f}")

            profit_margin = (profit / net_revenue * 100) if net_revenue > 0 else 0
            st.metric("Profit Margin", f"{profit_margin:.1f}%")

            break_even_price = total_costs / market_result['actual_quantity'] if market_result[
                                                                                     'actual_quantity'] > 0 else 0
            st.metric("Break-even Price", f"${break_even_price:.2f}")

        with col4:
            st.markdown("#### 🏟️ Operations")
            st.metric("Tickets Sold", f"{market_result['actual_quantity']:,.0f}")

            capacity_utilization = (market_result['actual_quantity'] / (stadium_capacity + stadium_renovations)) * 100
            st.metric("Capacity Utilization", f"{capacity_utilization:.1f}%")

            # Market status considering interventions
            shortage_surplus = market_result['shortage_surplus']
            if shortage_surplus > 100:
                st.metric("Market Status", "Shortage")
                st.caption(f"{shortage_surplus:,.0f} excess demand")
            elif shortage_surplus < -100:
                st.metric("Market Status", "Surplus")
                st.caption(f"{abs(shortage_surplus):,.0f} empty seats")
            else:
                st.metric("Market Status", "Balanced")
                st.caption("Supply ≈ Demand")

        # Government intervention impact on dashboard
        if price_control != "None" or tax_per_ticket > 0:
            st.info("📊 **Note**: All metrics reflect current government interventions")

        # Enhanced recommendations considering interventions
        st.subheader("💡 Strategic Recommendations")

        recommendations = []

        # Free market comparison for recommendations
        free_market_revenue = free_eq_price * free_eq_quantity
        free_market_profit = free_market_revenue - total_costs

        # Price optimization recommendations (considering interventions)
        if price_control == "None":
            if abs(ticket_price - free_eq_price) > 5:
                if ticket_price < free_eq_price:
                    potential_gain = free_market_revenue - net_revenue
                    recommendations.append({
                        "type": "success",
                        "title": "📈 Price Optimization",
                        "message": f"Increase price toward ${free_eq_price:.0f} (equilibrium) to potentially gain ${potential_gain:,.0f} in net revenue"
                    })
        elif price_control == "Price Ceiling":
            if control_price < ticket_price:
                recommendations.append({
                    "type": "warning",
                    "title": "⚠️ Price Ceiling Binding",
                    "message": f"Your desired price (${ticket_price}) is above ceiling (${control_price}). Focus on cost control or lobby for ceiling increase."
                })
        elif price_control == "Price Floor":
            if control_price > ticket_price:
                recommendations.append({
                    "type": "info",
                    "title": "📊 Price Floor Protection",
                    "message": f"Price floor (${control_price}) protects you from charging too low. Consider if higher price fits your strategy."
                })

        # Profitability recommendations
        if profit < 0:
            if tax_per_ticket > 0:
                profit_without_tax = (ticket_price * market_result['actual_quantity']) - total_costs
                if profit_without_tax > 0:
                    recommendations.append({
                        "type": "error",
                        "title": "💸 Tax Impact on Profitability",
                        "message": f"You'd be profitable without the ${tax_per_ticket} tax. Consider operational efficiency or lobby for tax reduction."
                    })
                else:
                    recommendations.append({
                        "type": "error",
                        "title": "💸 Fundamental Profitability Issue",
                        "message": f"Operating at ${abs(profit):,.0f} loss even before taxes. Reduce costs or increase revenue immediately."
                    })
            else:
                recommendations.append({
                    "type": "error",
                    "title": "💸 Profitability Crisis",
                    "message": f"Operating at ${abs(profit):,.0f} loss. Increase prices, reduce costs, or improve team performance."
                })

        # Tax-specific recommendations
        if tax_per_ticket > 0:
            tax_revenue_impact = tax_paid / net_revenue * 100 if net_revenue > 0 else 0
            if tax_revenue_impact > 20:
                recommendations.append({
                    "type": "warning",
                    "title": "🏛️ High Tax Burden",
                    "message": f"Tax represents {tax_revenue_impact:.1f}% of your revenue. Consider pricing strategies or cost reductions to maintain margins."
                })

        # Market efficiency recommendations
        if market_result['shortage_surplus'] > 1000:
            recommendations.append({
                "type": "info",
                "title": "🎫 High Demand Signal",
                "message": "Significant shortage suggests pricing below market value. If no price ceiling, consider gradual price increases."
            })
        elif market_result['shortage_surplus'] < -1000:
            recommendations.append({
                "type": "warning",
                "title": "🏟️ Low Demand Signal",
                "message": "Significant surplus suggests overpricing or low demand. Consider promotional pricing or demand-building initiatives."
            })

        # Display recommendations
        if not recommendations:
            st.success("✅ **Excellent Management!** Your club is performing optimally under current market conditions.")
        else:
            for rec in recommendations:
                if rec["type"] == "success":
                    st.success(f"**{rec['title']}**: {rec['message']}")
                elif rec["type"] == "warning":
                    st.warning(f"**{rec['title']}**: {rec['message']}")
                elif rec["type"] == "error":
                    st.error(f"**{rec['title']}**: {rec['message']}")
                else:
                    st.info(f"**{rec['title']}**: {rec['message']}")

        # Rest of the dashboard functionality (scenario saving, historical tracking) remains the same
        # but now all data includes the effects of government interventions...

        # Scenario saving with intervention data
        col1, col2 = st.columns(2)

        with col1:
            if st.button("💾 Save Current Scenario", type="primary"):
                scenario_data = {
                    'timestamp': pd.Timestamp.now(),
                    'price': ticket_price,
                    'consumer_price': market_result['consumer_price'],
                    'producer_price': market_result['producer_price'],
                    'gross_revenue': total_revenue,
                    'net_revenue': net_revenue,
                    'profit': profit,
                    'attendance': market_result['actual_quantity'],
                    'team_performance': team_performance,
                    'capacity_utilization': capacity_utilization,
                    'consumer_surplus': EconomicsCalculator.calculate_consumer_surplus(
                        market_result['consumer_price'], 150, 60000, total_demand_shift),
                    'price_control': price_control,
                    'control_price': control_price,
                    'tax_per_ticket': tax_per_ticket,
                    'tax_revenue': tax_paid,
                    'shortage_surplus': market_result['shortage_surplus']
                }
                st.session_state.scenario_history.append(scenario_data)
                st.success(f"✅ Scenario saved! Total scenarios: {len(st.session_state.scenario_history)}")

        with col2:
            if st.session_state.scenario_history and st.button("🗑️ Clear History"):
                st.session_state.scenario_history = []
                st.info("📊 Scenario history cleared")

        # Enhanced historical performance tracking
        if st.session_state.scenario_history:
            st.subheader("📊 Historical Performance")

            history_df = pd.DataFrame(st.session_state.scenario_history)

            # Create enhanced historical performance chart
            fig_history = make_subplots(
                rows=2, cols=2,
                subplot_titles=('Revenue Trends (Gross vs Net)', 'Government Intervention Effects',
                                'Market Balance Over Time', 'Profitability Analysis'),
                vertical_spacing=0.12
            )

            scenario_numbers = list(range(1, len(history_df) + 1))

            # Revenue trends
            fig_history.add_trace(
                go.Scatter(x=scenario_numbers, y=history_df['gross_revenue'], mode='lines+markers',
                           name='Gross Revenue', line=dict(color='lightgreen')),
                row=1, col=1
            )
            fig_history.add_trace(
                go.Scatter(x=scenario_numbers, y=history_df['net_revenue'], mode='lines+markers',
                           name='Net Revenue', line=dict(color='green')),
                row=1, col=1
            )

            # Government intervention effects
            fig_history.add_trace(
                go.Scatter(x=scenario_numbers, y=history_df['tax_revenue'], mode='lines+markers',
                           name='Tax Revenue', line=dict(color='orange'), showlegend=False),
                row=1, col=2
            )

            # Market balance
            fig_history.add_trace(
                go.Scatter(x=scenario_numbers, y=history_df['shortage_surplus'], mode='lines+markers',
                           name='Shortage/Surplus', line=dict(color='purple'), showlegend=False),
                row=2, col=1
            )
            # Add zero line for reference
            fig_history.add_hline(y=0, line_dash="dash", line_color="gray", row=2, col=1)

            # Profitability
            fig_history.add_trace(
                go.Scatter(x=scenario_numbers, y=history_df['profit'], mode='lines+markers',
                           name='Profit', line=dict(color='blue'), showlegend=False),
                row=2, col=2
            )
            fig_history.add_hline(y=0, line_dash="dash", line_color="red", row=2, col=2)

            # Update axis labels
            fig_history.update_xaxes(title_text="Scenario", row=1, col=1)
            fig_history.update_xaxes(title_text="Scenario", row=1, col=2)
            fig_history.update_xaxes(title_text="Scenario", row=2, col=1)
            fig_history.update_xaxes(title_text="Scenario", row=2, col=2)

            fig_history.update_yaxes(title_text="Revenue ($)", row=1, col=1)
            fig_history.update_yaxes(title_text="Tax Revenue ($)", row=1, col=2)
            fig_history.update_yaxes(title_text="Shortage/Surplus", row=2, col=1)
            fig_history.update_yaxes(title_text="Profit ($)", row=2, col=2)

            fig_history.update_layout(height=600, showlegend=True)
            st.plotly_chart(fig_history, use_container_width=True)

            # Enhanced performance summary with intervention tracking
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                avg_net_revenue = history_df['net_revenue'].mean()
                st.metric("Average Net Revenue", f"${avg_net_revenue:,.0f}")
                current_net = history_df['net_revenue'].iloc[-1]
                revenue_trend = "📈" if current_net > avg_net_revenue else "📉"
                st.caption(f"Trend: {revenue_trend}")

            with col2:
                avg_tax = history_df['tax_revenue'].mean()
                st.metric("Average Tax Paid", f"${avg_tax:,.0f}")
                if avg_tax > 0:
                    tax_share = (avg_tax / history_df['gross_revenue'].mean()) * 100
                    st.caption(f"~{tax_share:.1f}% of gross revenue")

            with col3:
                intervention_count = len(
                    history_df[(history_df['price_control'] != 'None') | (history_df['tax_per_ticket'] > 0)])
                st.metric("Scenarios with Interventions", intervention_count)
                intervention_rate = (intervention_count / len(history_df)) * 100
                st.caption(f"{intervention_rate:.1f}% of scenarios")

            with col4:
                profitable_scenarios = len(history_df[history_df['profit'] > 0])
                st.metric("Profitable Scenarios", profitable_scenarios)
                profitability_rate = (profitable_scenarios / len(history_df)) * 100
                st.caption(f"{profitability_rate:.1f}% success rate")

    # Educational sidebar (enhanced with intervention concepts)
    with st.sidebar:
        st.markdown("---")
        st.subheader("📚 Learning Resources")

        with st.expander("📊 Key Economic Concepts"):
            st.markdown("""
            **Supply & Demand**
            - **Demand**: Fan willingness to buy tickets (downward sloping)
            - **Supply**: Available stadium seats (upward sloping with capacity limit)
            - **Equilibrium**: Where supply meets demand (without intervention)

            **Government Interventions**
            - **Price Ceiling**: Maximum legal price (creates shortages if binding)
            - **Price Floor**: Minimum legal price (creates surpluses if binding)
            - **Taxes**: Per-unit fees (shift curves, create deadweight loss)

            **Elasticity**
            - **Elastic** (|PED| > 1): Price-sensitive consumers
            - **Inelastic** (|PED| < 1): Price-insensitive consumers  
            - **Tax Incidence**: More inelastic side bears larger tax burden

            **Market Efficiency**
            - **Consumer Surplus**: Fan benefit above price paid
            - **Producer Surplus**: Club profit above minimum cost
            - **Deadweight Loss**: Efficiency loss from intervention
            """)

        with st.expander("🧮 Formula Reference"):
            st.markdown("""
            **Price Elasticity of Demand (PED)**
            ```
            PED = (% Change in Quantity) / (% Change in Price)

            Midpoint Method:
            PED = [(Q₂-Q₁)/((Q₂+Q₁)/2)] / [(P₂-P₁)/((P₂+P₁)/2)]
            ```

            **Tax Incidence**
            ```
            Consumer Share = Es / (Es + Ed)
            Producer Share = Ed / (Es + Ed)
            where Es = supply elasticity, Ed = demand elasticity
            ```

            **Deadweight Loss**
            ```
            DWL = ½ × (Price Change) × (Quantity Change)
            ```

            **Total Welfare**
            ```
            Social Welfare = Consumer Surplus + Producer Surplus + Government Revenue
            ```
            """)

        with st.expander("🏛️ Government Intervention Guide"):
            st.markdown("""
            **When Price Controls Bind**
            - **Ceiling binds** when set below equilibrium price
            - **Floor binds** when set above equilibrium price
            - Non-binding controls have no market effect

            **Tax Effects**
            - **Legal incidence**: Who legally pays the tax
            - **Economic incidence**: Who actually bears the burden
            - Tax burden depends on elasticities, not legal requirement

            **Policy Trade-offs**
            - **Equity vs Efficiency**: Redistributive policies often reduce total welfare
            - **Revenue vs Welfare**: Tax revenue comes at cost of deadweight loss
            - **Political vs Economic**: Popular policies may be economically inefficient
            """)

if __name__ == "__main__":
    main()