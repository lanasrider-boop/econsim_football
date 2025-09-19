import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import List, Dict, Optional
import json
import random
from datetime import datetime
import time

# Configure page
st.set_page_config(
    page_title="AP Economics Business Simulator - Week 1",
    page_icon="🍞",
    layout="wide"
)


# Enhanced Business data classes
# Update the BusinessState class to enforce NEW PPC constraints
@dataclass
class BusinessState:
    name: str
    type: str
    day: int = 1
    cash: float = 1000.0
    daily_sales: int = 50
    fixed_costs: float = 100.0
    variable_cost: float = 2.0
    inventory: int = 100
    reputation: float = 50.0
    labor_hours: int = 8
    capital_goods: int = 1
    bread_production: int = 0
    pastry_production: int = 0
    max_production_capacity: int = 20  # Total items possible with 1 oven, 1 worker, 8 hours

    def get_max_bread_for_pastries(self, pastries: int) -> int:
        """Calculate max bread possible given pastry production (NEW: 1 pastry = 2 bread ratio)"""
        remaining_capacity = (self.max_production_capacity - pastries * 2)
        return max(remaining_capacity, 0)

    def get_max_pastries_for_bread(self, bread: int) -> int:
        """Calculate max pastries possible given bread production (NEW: 2 bread = 1 pastry capacity)"""
        remaining_capacity = self.max_production_capacity - bread
        return max(remaining_capacity // 2, 0)

    def is_production_feasible(self, bread: int, pastries: int) -> bool:
        """Check if production combination is on or inside PPC (NEW constraint)"""
        total_capacity_used = bread + (pastries * 2)  # Each pastry takes 2 units of capacity
        return total_capacity_used <= self.max_production_capacity

    def get_ppc_points(self) -> List[Dict[str, int]]:
        """Generate PPC points: Max 20 bread OR 10 pastries"""
        points = []
        for pastries in range(0, 11):  # 0 to 10 pastries
            max_bread = self.max_production_capacity - (pastries * 2)
            if max_bread >= 0:
                points.append({"bread": max_bread, "pastries": pastries})
        return points

    @property
    def daily_revenue(self):
        # Different prices for bread and pastries
        bread_price = 3.0
        pastry_price = 6.0  # Higher price since pastries take more resources
        return (bread_price * self.bread_production) + (pastry_price * self.pastry_production)

    @property
    def daily_profit(self):
        return self.daily_revenue - self.fixed_costs - (
                    self.variable_cost * (self.bread_production + self.pastry_production))

    @property
    def total_costs(self):
        return self.fixed_costs + (self.variable_cost * (self.bread_production + self.pastry_production))


@dataclass
class Week1Event:
    id: str
    title: str
    description: str
    day_range: tuple
    ap_topic: str
    economic_concepts: List[str]
    scenario_data: Dict
    effects: Dict
    learning_objective: str
    bakery_specific: bool = True


@dataclass
class APQuestion:
    id: str
    ap_topic: str
    week: int
    difficulty: str
    question: str
    options: List[str]
    correct_answer: int
    explanation: str
    ap_connection: str
    points: int = 1
    formula_used: Optional[str] = None
    business_context: str = "bakery"


# Initialize session state
if 'simulation_mode' not in st.session_state:
    st.session_state.simulation_mode = False
if 'business' not in st.session_state:
    st.session_state.business = None
if 'current_event' not in st.session_state:
    st.session_state.current_event = None
if 'awaiting_answer' not in st.session_state:
    st.session_state.awaiting_answer = False
if 'week1_progress' not in st.session_state:
    st.session_state.week1_progress = {
        "scarcity": 0,
        "opportunity_cost": 0,
        "ppc": 0,
        "factors_of_production": 0,
        "economic_systems": 0,
        "comparative_advantage": 0
    }
if 'questions_answered' not in st.session_state:
    st.session_state.questions_answered = 0
if 'total_points' not in st.session_state:
    st.session_state.total_points = 0
if 'business_history' not in st.session_state:
    st.session_state.business_history = []
if 'vocabulary_unlocked' not in st.session_state:
    st.session_state.vocabulary_unlocked = []

# Bakery-focused business template
bakery_template = {
    "name": "Anadolu Bakery",
    "fixed_costs": 200,  # Rent, insurance
    "variable_cost": 2.20,  # Ingredients per unit
    "inventory": 150,
    "description": "Traditional Turkish breads and pastries",
    "labor_intensive": True,
    "primary_factors": ["labor", "land"],
    "comparative_advantage": "handmade_traditional_goods"
}

# Vocabulary system with Turkish integration
vocabulary_terms = {
    "scarcity": {
        "english": "Scarcity",
        "turkish": "Kıtlık",
        "definition": "Limited resources to meet unlimited wants",
        "turkish_example": "Fırında sadece 2 fırın var ama 100 müşteri ekmek istiyor - bu kıtlık örneğidir.",
        "business_example": "Your bakery can only bake 80 loaves per day but 120 customers want bread"
    },
    "opportunity_cost": {
        "english": "Opportunity Cost",
        "turkish": "Fırsat Maliyeti",
        "definition": "Value of the next best alternative forgone",
        "turkish_example": "Ekmek yapmak için harcanan zaman, börek yapamama maliyetidir.",
        "business_example": "Time spent baking bread means you can't make pastries"
    },
    "factors_of_production": {
        "english": "Factors of Production",
        "turkish": "Üretim Faktörleri",
        "definition": "Land, Labor, Capital, Entrepreneurship",
        "turkish_example": "Fırın (sermaye), fırıncı (işgücü), buğday tarlası (toprak), patron kararları (girişimcilik)",
        "business_example": "Oven (capital), baker (labor), wheat fields (land), your decisions (entrepreneurship)"
    },
    "ppc": {
        "english": "Production Possibilities Curve",
        "turkish": "Üretim İmkanları Eğrisi",
        "definition": "Shows maximum production combinations possible",
        "turkish_example": "Günde ya 20 ekmek ya da 10 börek, ya da ikisinin karışımı yapılabilir.",
        "business_example": "You can make 20 breads OR 10 pastries OR some combination daily"
    },
    "comparative_advantage": {
        "english": "Comparative Advantage",
        "turkish": "Karşılaştırmalı Üstünlük",
        "definition": "Lower opportunity cost in producing a good",
        "turkish_example": "Geleneksel ekmek yapımında daha düşük fırsat maliyetiniz varsa, börek yerine ekmek yapmalısınız.",
        "business_example": "If you're better at bread than pastries relative to competitors, specialize in bread"
    }
}

# UPDATED Week 1 Bakery-Specific Events - DAY 1 = SCARCITY
week1_events = [
    Week1Event(
        id="morning_rush_scarcity",
        title="🚨 Sabah Yoğunluğu - Morning Rush Scarcity!",
        description="""
        **SCARCITY CRISIS at Anadolu Bakery!**

        It's 7 AM and the morning rush begins! You face the fundamental economic problem:

        **SCARCITY (KITLIK)**: You have unlimited customer demand but limited resources:
        - Only 8 hours until closing
        - Only 2 ovens working (your 3rd oven broke yesterday)
        - Only enough flour for 80 loaves
        - Only 1 experienced baker (you) + 1 apprentice

        **The Problem:** 120 customers want fresh bread, but you can only make 80 loaves today.

        Who gets the bread? How do you decide? This is scarcity forcing choice!
        """,
        day_range=(1, 1),  # FIXED: Day 1 only for scarcity
        ap_topic="1.1_scarcity",
        economic_concepts=["scarcity", "unlimited_wants", "limited_resources", "choice"],
        scenario_data={
            "total_demand": 120,
            "production_capacity": 80,
            "limiting_factors": ["oven_capacity", "flour_shortage", "labor_hours"],
            "customer_types": {
                "regular_customers": 40,
                "morning_commuters": 50,
                "restaurant_orders": 30
            }
        },
        effects={"reputation_varies": True, "customer_loyalty": True},
        learning_objective="Understand that scarcity forces choices because wants exceed resources"
    ),

    Week1Event(
        id="bread_vs_pastry_opportunity_cost",
        title="⏰ Ekmek mi Börek mi? - Bread or Pastry Opportunity Cost",
        description="""
        **OPPORTUNITY COST DECISION**

        You have exactly 6 hours of prime baking time remaining today. You must choose:

        **Option A: Focus on Bread (Ekmek)**
        - Can make 60 loaves
        - Profit per loaf: ₺2
        - Total profit: ₺120

        **Option B: Focus on Pastries (Börek)**  
        - Can make 30 pastries
        - Profit per pastry: ₺5
        - Total profit: ₺150

        **Option C: Mixed Production**
        - 30 loaves + 15 pastries
        - Total profit: ₺135

        **Remember:** Opportunity cost = value of your next best alternative!
        What do you choose and what do you give up?
        """,
        day_range=(2, 2),  # Day 2 for opportunity cost
        ap_topic="1.1_opportunity_cost",
        economic_concepts=["opportunity_cost", "trade_offs", "resource_allocation", "production_choice"],
        scenario_data={
            "time_available": 6,
            "bread_option": {"quantity": 60, "profit_per_unit": 2, "total_profit": 120},
            "pastry_option": {"quantity": 30, "profit_per_unit": 5, "total_profit": 150},
            "mixed_option": {"bread": 30, "pastries": 15, "total_profit": 135}
        },
        effects={"production_choice_matters": True, "profit_varies": True},
        learning_objective="Calculate opportunity cost as the value of the next best alternative forgone"
    ),

    Week1Event(
        id="bread_pastry_ppc",
        title="📈 Üretim İmkânları - Production Possibilities Curve",
        description="""
        **YOUR BAKERY'S PRODUCTION POSSIBILITIES**

        With your current resources (8 hours, 2 ovens, flour stock), you face this production constraint:

        **Maximum Bread Only:** 20 loaves (0 pastries)
        **Maximum Pastries Only:** 0 loaves (10 pastries) 
        **Combination Options:**
        - 18 bread + 1 pastry
        - 16 bread + 2 pastries  
        - 10 bread + 5 pastries
        - 4 bread + 8 pastries

        **Why this ratio?** Each pastry requires double the time and oven space of bread!

        **PPC Analysis:**
        - Points ON the curve = Efficient (using all resources)
        - Points INSIDE = Inefficient (wasted resources)
        - Points OUTSIDE = Impossible (not enough resources)

        **Today's Question:** Where on your PPC will you produce, and what's the opportunity cost?
        """,
        day_range=(3, 3),  # MOVED: Day 3 for PPC (after scarcity and opportunity cost)
        ap_topic="1.3_ppc",
        economic_concepts=["ppc", "efficiency", "opportunity_cost", "resource_allocation", "production_combinations"],
        scenario_data={
            "ppc_points": [
                {"bread": 20, "pastries": 0},
                {"bread": 18, "pastries": 1},
                {"bread": 16, "pastries": 2},
                {"bread": 10, "pastries": 5},
                {"bread": 4, "pastries": 8},
                {"bread": 0, "pastries": 10}
            ],
            "resources": {"hours": 8, "ovens": 2, "flour": "limited"}
        },
        effects={"ppc_choice_matters": True, "efficiency_tracked": True},
        learning_objective="Use PPC to understand production possibilities and opportunity cost trade-offs"
    ),

    Week1Event(
        id="production_factors_crisis",
        title="🏭 Üretim Faktörleri Krizi - Production Factors Crisis",
        description="""
        **ALL FOUR FACTORS OF PRODUCTION ARE THREATENED!**

        **LAND (Toprak):** Your flour supplier's wheat fields had a bad harvest - flour prices doubled!
        **LABOR (İşgücü):** Your skilled baker is sick and might be out for 3 days  
        **CAPITAL (Sermaye):** Your main oven is making strange noises and might break down
        **ENTREPRENEURSHIP (Girişimcilik):** YOU must decide which factor to secure first with limited money

        You have ₺500 available. Each solution costs:
        - Secure premium flour supply: ₺400
        - Hire temporary skilled baker: ₺300  
        - Emergency oven repair service: ₺350
        - All require your decision-making (entrepreneurship)

        Which factor of production do you prioritize?
        """,
        day_range=(4, 4),
        ap_topic="1.1_factors_of_production",
        economic_concepts=["land", "labor", "capital", "entrepreneurship", "factors_of_production"],
        scenario_data={
            "available_cash": 500,
            "factor_solutions": {
                "land": {"cost": 400, "urgency": "medium", "impact": "ingredient_quality"},
                "labor": {"cost": 300, "urgency": "high", "impact": "production_capacity"},
                "capital": {"cost": 350, "urgency": "high", "impact": "production_ability"},
                "entrepreneurship": {"cost": 0, "urgency": "constant", "impact": "all_decisions"}
            }
        },
        effects={"factor_choice_impacts_business": True},
        learning_objective="Identify the four factors of production and understand their critical roles"
    ),

    Week1Event(
        id="government_health_inspection",
        title="🏛️ Sağlık Müfettişi - Health Inspector Visits",
        description="""
        **ECONOMIC SYSTEM IN ACTION**

        A government health inspector arrives unexpectedly! This shows how Turkey's mixed economy works:

        **MARKET ECONOMY elements:** You still choose what to bake, set your recipes, decide hours
        **GOVERNMENT REGULATION elements:** Must follow health codes, get permits, pass inspections

        **New Requirements:**
        - Install hand-washing station: ₺200
        - Get food safety certificate: ₺150  
        - Temperature monitoring system: ₺100
        - Total compliance cost: ₺450

        **The Economic Question:** How does government regulation change your free market decisions?
        """,
        day_range=(5, 5),
        ap_topic="1.2_economic_systems",
        economic_concepts=["market_economy", "mixed_economy", "government_regulation", "compliance_costs"],
        scenario_data={
            "system_type": "mixed_economy",
            "market_freedoms": ["product_choice", "recipe_decisions", "operating_hours"],
            "government_controls": ["health_standards", "safety_requirements", "licensing"],
            "compliance_costs": 450
        },
        effects={"system_understanding": True, "regulatory_costs": 450},
        learning_objective="Understand how mixed economies combine market freedom with government regulation"
    ),

    Week1Event(
        id="supplier_trade_comparative_advantage",
        title="🤝 Tedarikçi Anlaşması - Supplier Trade Deal",
        description="""
        **COMPARATIVE ADVANTAGE OPPORTUNITY**

        A local börek specialist approaches you with a trade proposal:

        **YOUR BAKERY produces per hour:**
        - 10 bread loaves OR 5 pastries

        **THEIR SHOP produces per hour:**
        - 4 bread loaves OR 8 pastries

        **Trade Proposal:** They want to trade 16 pastries for 20 bread loaves

        **Analysis Questions:**
        - Who has absolute advantage in bread? In pastries?
        - Who has comparative advantage in bread? In pastries?
        - What's your opportunity cost of 1 bread? 1 pastry?
        - What's their opportunity cost of 1 bread? 1 pastry?
        - Should you accept this trade?
        """,
        day_range=(6, 7),
        ap_topic="1.4_comparative_advantage",
        economic_concepts=["absolute_advantage", "comparative_advantage", "specialization", "trade",
                           "opportunity_cost"],
        scenario_data={
            "your_production": {"bread_per_hour": 10, "pastries_per_hour": 5},
            "their_production": {"bread_per_hour": 4, "pastries_per_hour": 8},
            "trade_offer": {"they_give": 16, "they_want": 20, "item_ratio": "0.8 pastries per bread"}
        },
        effects={"trade_decision_impacts": True, "specialization_benefits": True},
        learning_objective="Calculate comparative advantage and evaluate gains from trade"
    )
]

# UPDATED Week 1 Questions with new PPC values
week1_questions = [
    APQuestion(
        id="bakery_scarcity",
        ap_topic="1.1_scarcity",
        week=1,
        difficulty="easy",
        question="""
        Your bakery has 120 customers wanting fresh bread, but you can only bake 80 loaves today due to limited ovens, flour, and labor time.

        This situation best demonstrates:
        """,
        options=[
            "Market failure in the bread industry",
            "Inefficient production methods",
            "The economic problem of scarcity",
            "Poor business management",
            "Excessive customer demand"
        ],
        correct_answer=2,
        explanation="""
        This is a perfect example of scarcity - the fundamental economic problem where unlimited wants (120 customers wanting bread) exceed limited resources (capacity to bake only 80 loaves). Scarcity forces you to make choices about who gets the bread and how to allocate your limited baking resources.
        """,
        ap_connection="AP Microeconomics Topic 1.1: Scarcity forces choice due to unlimited wants and limited resources",
        points=1
    ),

    APQuestion(
        id="bread_pastry_opportunity_cost",
        ap_topic="1.1_opportunity_cost",
        week=1,
        difficulty="medium",
        question="""
        You have 6 hours of baking time. You can make either:
        - 60 bread loaves (₺2 profit each) = ₺120 total profit
        - 30 pastries (₺5 profit each) = ₺150 total profit

        If you choose to make bread, your opportunity cost is:
        """,
        options=[
            "₺120 (the profit from bread)",
            "₺150 (the profit from pastries)",
            "₺30 (the difference in profit)",
            "6 hours (the time spent baking)",
            "30 pastries (the quantity not made)"
        ],
        correct_answer=1,
        explanation="""
        Opportunity cost is the value of the next best alternative forgone. If you choose bread over pastries, you give up the ₺150 profit you could have earned from pastries. The opportunity cost is always what you sacrifice, not what you gain.
        """,
        ap_connection="AP Microeconomics Topic 1.1: Opportunity cost calculation",
        points=2,
        formula_used="Opportunity Cost = Value of Next Best Alternative Forgone"
    ),

    APQuestion(
        id="bakery_factors_production",
        ap_topic="1.1_factors_of_production",
        week=1,
        difficulty="easy",
        question="""
        In your bakery business:
        - Wheat fields that supply your flour represent _____
        - Your skilled bakers represent _____  
        - Your ovens and mixing equipment represent _____
        - Your decision-making and risk-taking represent _____

        The correct sequence is:
        """,
        options=[
            "Land, Labor, Capital, Entrepreneurship",
            "Labor, Land, Capital, Entrepreneurship",
            "Capital, Labor, Land, Entrepreneurship",
            "Land, Capital, Labor, Entrepreneurship",
            "Entrepreneurship, Land, Labor, Capital"
        ],
        correct_answer=0,
        explanation="""
        The four factors of production are: Land (natural resources like wheat fields), Labor (human work like skilled bakers), Capital (tools and equipment like ovens), and Entrepreneurship (decision-making and risk-taking by business owners).
        """,
        ap_connection="AP Microeconomics Topic 1.1: Four Factors of Production",
        points=1
    ),

    APQuestion(
        id="health_inspection_economic_system",
        ap_topic="1.2_economic_systems",
        week=1,
        difficulty="medium",
        question="""
        Your bakery operates freely choosing products and prices, but must comply with government health regulations requiring ₺450 in safety equipment.

        This illustrates:
        """,
        options=[
            "A pure market economy with complete business freedom",
            "A command economy with total government control",
            "A mixed economy combining market freedom with regulation",
            "Market failure requiring government intervention",
            "The transition from market to command economy"
        ],
        correct_answer=2,
        explanation="""
        This is a mixed economy - you retain market freedoms (choosing what to bake, setting prices) while government provides regulation (health and safety standards). Most real economies are mixed, combining market mechanisms with selective government oversight for public welfare.
        """,
        ap_connection="AP Microeconomics Topic 1.2: Economic Systems",
        points=2
    ),

    APQuestion(
        id="bread_pastry_ppc",
        ap_topic="1.3_ppc",
        week=1,
        difficulty="medium",
        question="""
        Your bakery's PPC shows these NEW production possibilities:
        - 20 bread, 0 pastries
        - 16 bread, 2 pastries  
        - 10 bread, 5 pastries
        - 0 bread, 10 pastries

        Moving from 16 bread + 2 pastries to 10 bread + 5 pastries, the opportunity cost of 3 additional pastries is:
        """,
        options=[
            "3 bread loaves",
            "6 bread loaves",
            "10 bread loaves",
            "16 bread loaves",
            "Cannot be determined"
        ],
        correct_answer=1,
        explanation="""
        Moving from (16 bread, 2 pastries) to (10 bread, 5 pastries):
        - You gain: 5 - 2 = 3 additional pastries  
        - You give up: 16 - 10 = 6 bread loaves

        The opportunity cost of 3 additional pastries is 6 bread loaves.
        """,
        ap_connection="AP Microeconomics Topic 1.3: PPC and Opportunity Cost",
        points=2,
        formula_used="Opportunity Cost = Units Given Up ÷ Units Gained"
    ),

    APQuestion(
        id="bakery_comparative_advantage",
        ap_topic="1.4_comparative_advantage",
        week=1,
        difficulty="hard",
        question="""
        Production per hour:
        Your bakery: 10 bread OR 5 pastries
        Börek shop: 4 bread OR 8 pastries

        Who has comparative advantage in bread production?
        """,
        options=[
            "Your bakery, because 10 > 4 (absolute advantage)",
            "Börek shop, because they specialize in pastries",
            "Your bakery, because opportunity cost of bread is lower",
            "Börek shop, because 8 > 5 in pastries",
            "Neither has comparative advantage"
        ],
        correct_answer=2,
        explanation="""
        Comparative advantage depends on opportunity cost:

        Your opportunity cost of 1 bread = 5/10 = 0.5 pastries
        Their opportunity cost of 1 bread = 8/4 = 2 pastries

        Since 0.5 < 2, your opportunity cost of bread is lower, so you have comparative advantage in bread production.
        """,
        ap_connection="AP Microeconomics Topic 1.4: Comparative Advantage",
        points=3,
        formula_used="Opportunity Cost = What You Give Up ÷ What You Gain"
    )
]


def create_vocabulary_boost():
    """Vocabulary boost section with Turkish integration"""
    st.write("### 💡 Vocabulary Boost - Kelime Destegi")

    # Show unlocked vocabulary
    if st.session_state.vocabulary_unlocked:
        for term_key in st.session_state.vocabulary_unlocked:
            if term_key in vocabulary_terms:
                term = vocabulary_terms[term_key]

                with st.expander(f"📚 {term['english']} - {term['turkish']}"):
                    st.write(f"**Definition:** {term['definition']}")
                    st.write(f"**Turkish Example:** {term['turkish_example']}")
                    st.write(f"**Your Bakery:** {term['business_example']}")
    else:
        st.info("🔒 Vocabulary terms unlock as you progress through scenarios!")

    # Vocabulary quiz
    if len(st.session_state.vocabulary_unlocked) >= 2:
        st.write("**Quick Vocabulary Check:**")
        term_key = random.choice(st.session_state.vocabulary_unlocked)
        term = vocabulary_terms[term_key]

        quiz_answer = st.radio(
            f"What does '{term['turkish']}' mean in English?",
            options=[term['english'], "Market Price", "Economic Growth", "Consumer Choice"],
            key=f"vocab_quiz_{term_key}"
        )

        if st.button("Check Vocabulary", key="vocab_check"):
            if quiz_answer == term['english']:
                st.success(f"✅ Correct! {term['turkish']} = {term['english']}")
            else:
                st.error(f"❌ Try again! {term['turkish']} = {term['english']}")


def create_business_dashboard(business: BusinessState):
    """Enhanced dashboard focused on Week 1 concepts (NO PRICING)"""
    st.write("### 📊 Anadolu Bakery Dashboard")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        # Revenue without showing price (Week 2 concept)
        st.metric("💰 Daily Revenue", f"₺{business.daily_revenue:.2f}")
        st.metric("📊 Total Production", f"{business.daily_sales} items")

    with col2:
        st.metric("💵 Daily Profit", f"₺{business.daily_profit:.2f}")
        st.metric("💳 Total Cash", f"₺{business.cash:.2f}")

    with col3:
        st.metric("🍞 Bread Made", f"{business.bread_production}")
        st.metric("🥧 Pastries Made", f"{business.pastry_production}")

    with col4:
        st.metric("⭐ Reputation", f"{business.reputation:.1f}%")
        st.metric("🕐 Labor Hours Used", f"{business.labor_hours}/8")


def display_week1_event(event: Week1Event):
    """Display Week 1 economics event with enhanced context"""
    st.error(f"🚨 **{event.title}**")

    # Event description
    st.markdown(event.description)

    # Learning objective with Turkish
    st.info(f"**📚 Learning Goal:** {event.learning_objective}")

    # Unlock vocabulary
    for concept in event.economic_concepts:
        if concept in vocabulary_terms and concept not in st.session_state.vocabulary_unlocked:
            st.session_state.vocabulary_unlocked.append(concept)

    # Show scenario data in a more visual way
    if event.scenario_data:
        with st.expander("📊 Scenario Details - Senaryo Detayları"):
            for key, value in event.scenario_data.items():
                if isinstance(value, dict):
                    st.write(f"**{key.replace('_', ' ').title()}:**")
                    for subkey, subvalue in value.items():
                        st.write(f"  • {subkey}: {subvalue}")
                else:
                    st.write(f"**{key.replace('_', ' ').title()}:** {value}")


def display_ap_question(question: APQuestion, event: Week1Event):
    """Display AP question with better context and controls"""
    st.write("---")
    st.write("### 📝 Economics Question - You Must Answer to Continue!")
    st.warning("⚠️ Your answer affects your bakery's success!")

    col1, col2 = st.columns([3, 1])

    with col1:
        # Question header
        st.write(f"**📚 Topic:** {question.ap_connection}")
        st.write(f"**⭐ Difficulty:** {question.difficulty.title()}")
        st.write(f"**🎯 Points:** {question.points}")

        if question.formula_used:
            st.code(f"Formula: {question.formula_used}")

        st.write("")
        st.write(f"**Question:**")
        st.write(question.question)

        # Answer options
        answer = st.radio(
            "Select your answer:",
            options=range(len(question.options)),
            format_func=lambda x: f"{chr(65 + x)}. {question.options[x]}",
            key=f"q_{question.id}_{event.id}"
        )

    with col2:
        # Vocabulary hints
        st.write("**💡 Vocabulary Hints:**")
        for concept in event.economic_concepts:
            if concept in vocabulary_terms:
                term = vocabulary_terms[concept]
                st.write(f"**{term['turkish']}** = {term['english']}")

        st.write("")
        st.write("**🍞 Bakery Focus:**")
        st.write("• Think about your daily baking decisions")
        st.write("• Consider your resource limitations")
        st.write("• What trade-offs do you face?")

    return answer


def apply_event_effects(business: BusinessState, event: Week1Event, correct_answer: bool):
    """Apply business effects based on economic understanding"""

    if event.id == "morning_rush_scarcity":
        if correct_answer:
            business.reputation += 15
            business.daily_sales = min(business.daily_sales + 10, 80)  # Scarcity limit
            st.success(
                "✅ Great scarcity management! You efficiently allocated limited resources and kept customers happy despite shortages.")
        else:
            business.reputation -= 10
            business.daily_sales = max(business.daily_sales - 15, 40)
            st.error("❌ Poor scarcity handling led to customer frustration and inefficient resource use.")

    elif event.id == "bread_vs_pastry_opportunity_cost":
        if correct_answer:
            # Good opportunity cost analysis
            business.cash += 150  # Maximum profit scenario
            business.bread_production = 30
            business.pastry_production = 15
            st.success("✅ Excellent opportunity cost analysis! You chose the most profitable production mix.")
        else:
            # Poor opportunity cost understanding
            business.cash += 100  # Suboptimal choice
            business.bread_production = 60
            business.pastry_production = 0
            st.error("❌ Missed opportunity cost concept - you chose a less profitable option.")

    elif event.id == "production_factors_crisis":
        if correct_answer:
            business.reputation += 12
            business.fixed_costs -= 20  # Efficient factor management
            st.success("✅ Smart factor of production prioritization prevented bigger problems!")
        else:
            business.fixed_costs += 100  # Crisis worsened
            business.daily_sales -= 10
            st.error("❌ Poor understanding of production factors led to operational problems.")

    elif event.id == "government_health_inspection":
        if correct_answer:
            business.cash -= 450  # Compliance costs
            business.reputation += 20  # Good standing with authorities
            st.success("✅ You understand mixed economy dynamics! Compliance costs now, but better reputation.")
        else:
            business.cash -= 600  # Penalties + compliance
            business.reputation -= 15
            st.error("❌ Poor understanding of economic systems led to penalties and compliance issues.")

    elif event.id == "bread_pastry_ppc":
        if correct_answer:
            # Efficient production on PPC
            business.daily_sales += 10
            business.bread_production = 10  # NEW: Updated to reflect new PPC
            business.pastry_production = 5
            st.success("✅ Excellent PPC analysis! You're producing efficiently on your production frontier.")
        else:
            # Inefficient production inside PPC
            business.daily_sales -= 5
            business.bread_production = 8  # NEW: Updated values
            business.pastry_production = 2
            st.error("❌ Inefficient production - you're operating inside your PPC!")

    elif event.id == "supplier_trade_comparative_advantage":
        if correct_answer:
            # Beneficial specialization and trade
            business.cash += 200
            business.daily_sales += 25
            st.success("✅ Great comparative advantage analysis! Specialization and trade increased profits.")
        else:
            # Missed trade benefits
            business.cash -= 50
            st.error("❌ Missed comparative advantage benefits - you could have gained from trade.")


def advance_business_day():
    """Advance to next day with next day button control"""
    if st.button("🌅 Next Day - Sonraki Gün", key="next_day", type="primary"):
        business = st.session_state.business

        # Apply daily operations
        daily_profit = business.daily_profit
        business.cash += daily_profit

        # Record history
        st.session_state.business_history.append({
            'day': business.day,
            'cash': business.cash,
            'daily_profit': daily_profit,
            'daily_sales': business.daily_sales,
            'reputation': business.reputation,
            'bread_production': business.bread_production,
            'pastry_production': business.pastry_production
        })

        # Advance day
        business.day += 1

        # Check for new events (Week 1 = Days 1-7)
        if business.day <= 7:
            event = get_event_for_day(business.day)
            if event:
                st.session_state.current_event = event
                st.session_state.awaiting_answer = True

        st.rerun()


def get_event_for_day(day: int) -> Optional[Week1Event]:
    """Get bakery event for current day - UPDATED for fixed day mapping"""
    # Fixed mapping: each day gets specific events
    day_to_events = {
        1: ["morning_rush_scarcity"],  # Day 1 = Scarcity only
        2: ["bread_vs_pastry_opportunity_cost"],  # Day 2 = Opportunity Cost
        3: ["bread_pastry_ppc"],  # Day 3 = PPC
        4: ["production_factors_crisis"],  # Day 4 = Factors of Production
        5: ["government_health_inspection"],  # Day 5 = Economic Systems
        6: ["supplier_trade_comparative_advantage"],  # Day 6-7 = Comparative Advantage
        7: ["supplier_trade_comparative_advantage"]
    }

    if day in day_to_events:
        event_ids = day_to_events[day]
        possible_events = [
            event for event in week1_events
            if event.id in event_ids
        ]
        if possible_events:
            return random.choice(possible_events)

    return None


def get_question_for_event(event: Week1Event) -> APQuestion:
    """Get appropriate question for the event"""
    matching_questions = [
        q for q in week1_questions
        if q.ap_topic == event.ap_topic
    ]

    if matching_questions:
        return random.choice(matching_questions)
    else:
        return random.choice(week1_questions)


# Fix the slider issue in business_simulation_page() function
def business_simulation_page():
    """Main bakery simulation page with UPDATED PPC constraints"""
    business = st.session_state.business

    st.title(f"🍞 {business.name} - Week 1 Economics Challenge")
    st.write(
        f"**Day {business.day}/7** | **NEW Production Constraint: Max 20 bread OR 10 pastries (1 pastry = 2 bread capacity)**")

    # Show PPC constraint info
    st.info(
        "📊 **NEW PPC Constraint**: Each pastry requires double the resources of bread. Max production: 20 bread OR 10 pastries!")

    # Handle events and questions first
    if st.session_state.awaiting_answer and st.session_state.current_event:
        event = st.session_state.current_event

        # Display event
        display_week1_event(event)

        # Display question
        question = get_question_for_event(event)
        answer = display_ap_question(question, event)

        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("📤 Submit Answer - Cevabı Gönder", key="submit_answer", type="primary"):
                st.session_state.questions_answered += 1

                if answer == question.correct_answer:
                    st.success("✅ **Doğru! Correct!**")
                    st.write(f"**Explanation:** {question.explanation}")

                    # Update progress
                    topic_key = question.ap_topic.split('_')[1] if '_' in question.ap_topic else question.ap_topic
                    if topic_key in st.session_state.week1_progress:
                        st.session_state.week1_progress[topic_key] = min(3,
                                                                         st.session_state.week1_progress[topic_key] + 1)

                    st.session_state.total_points += question.points
                    apply_event_effects(business, event, True)
                else:
                    st.error("❌ **Yanlış! Incorrect**")
                    st.write(
                        f"**Correct Answer:** {chr(65 + question.correct_answer)}. {question.options[question.correct_answer]}")
                    st.write(f"**Explanation:** {question.explanation}")
                    apply_event_effects(business, event, False)

                # Clear event
                st.session_state.current_event = None
                st.session_state.awaiting_answer = False

                time.sleep(3)
                st.rerun()

        with col2:
            if st.button("💡 Hint - İpucu", key="hint"):
                st.info("💡 Check the vocabulary section! Think about the economic concept involved.")

        with col3:
            if st.button("⏭️ Skip (Lose Points)", key="skip"):
                st.warning("⚠️ Skipping will hurt your bakery's performance!")
                apply_event_effects(business, event, False)
                st.session_state.current_event = None
                st.session_state.awaiting_answer = False
                st.rerun()

        return

    # Normal business operations display
    create_business_dashboard(business)

    col1, col2 = st.columns([2, 1])

    with col1:
        # NEW production control with UPDATED PPC constraints
        st.write("### 🎛️ Production Decisions - NEW PPC in Action")

        # Show current PPC points
        ppc_points = business.get_ppc_points()
        st.write("**Your NEW Production Possibilities:**")
        ppc_df = pd.DataFrame(ppc_points)
        st.dataframe(ppc_df, hide_index=True)

        st.write("---")

        # Pastry slider first (0-10 pastries max)
        pastry_production = st.slider(
            "🥧 Pastry Production (Börek Üretimi)",
            0, 10, business.pastry_production,
            help="Max 10 pastries. Each pastry uses double the resources of bread"
        )

        # Calculate max bread given pastry choice: 20 - (pastries * 2)
        max_bread_possible = business.get_max_bread_for_pastries(pastry_production)

        # FIX: Ensure min_value is less than max_value
        min_bread = 0
        max_bread = max(max_bread_possible, 1)  # Ensure max is at least 1
        current_bread = min(business.bread_production, max_bread_possible)

        bread_production = st.slider(
            "🍞 Bread Production (Ekmek Üretimi)",
            min_bread, max_bread, current_bread,  # Now guaranteed min < max
            help=f"Max {max_bread_possible} bread possible with {pastry_production} pastries"
        )

        # Update business state + efficiency analysis
        if business.is_production_feasible(bread_production, pastry_production):
            old_bread, old_pastries = business.bread_production, business.pastry_production

            if bread_production != old_bread or pastry_production != old_pastries:
                business.bread_production = bread_production
                business.pastry_production = pastry_production
                business.daily_sales = bread_production + pastry_production

                # Opportunity cost with NEW calculation
                if bread_production > old_bread:
                    cost = (bread_production - old_bread) / 2
                    st.info(
                        f"💡 Opportunity Cost: {bread_production - old_bread} more bread = {cost:.1f} pastries forgone")
                elif pastry_production > old_pastries:
                    cost = (pastry_production - old_pastries) * 2
                    st.info(
                        f"💡 Opportunity Cost: {pastry_production - old_pastries} more pastries = {cost} bread forgone")

            # NEW Efficiency calculation: bread + (pastries * 2) out of 20
            resources_used = bread_production + (pastry_production * 2)
            efficiency = (resources_used / business.max_production_capacity) * 100

            if efficiency == 100:
                st.success("✅ Perfect Efficiency: On your PPC!")
            elif efficiency > 95:
                st.success("✅ High Efficiency: Near max capacity!")
            elif efficiency > 80:
                st.warning("⚠️ Good Efficiency: Some capacity unused.")
            else:
                st.error("❌ Low Efficiency: Way inside your PPC!")

            st.metric("Production Efficiency", f"{efficiency:.1f}%")

        else:
            st.error("❌ This combination exceeds your capacity! Adjust values.")

        # Show PPC visualization with new logic
        create_ppc_visualization_enhanced(business)

    with col2:
        create_vocabulary_boost()

        # Progress tracking
        st.write("### 📈 Week 1 Progress")
        progress = st.session_state.week1_progress
        mastered = sum(1 for score in progress.values() if score >= 3)

        st.metric("Topics Mastered", f"{mastered}/6")
        st.metric("Questions Answered", st.session_state.questions_answered)
        st.metric("Total Points", st.session_state.total_points)

        if mastered >= 4:
            st.success("🌟 Great progress!")
        elif mastered >= 2:
            st.warning("📚 Keep learning!")
        else:
            st.info("📖 Focus on fundamentals")

    # Day advancement
    st.write("---")
    if business.day <= 7:
        advance_business_day()
    else:
        if st.button("🎓 Complete Week 1 - Hafta 1'i Tamamla", type="primary"):
            show_week1_results()


# UPDATED: Reorganize events to follow your exact order
def get_event_for_day(day: int) -> Optional[Week1Event]:
    """Get bakery event for current day - REORGANIZED for correct topic order"""
    # Fixed mapping following your specified order:
    # scarcity, resource allocation and economic systems, production possibilities curve,
    # comparative advantage and trade, cost-benefit analysis, marginal analysis and consumer choice

    day_to_events = {
        1: ["morning_rush_scarcity"],  # Day 1 = Scarcity
        2: ["production_factors_crisis"],  # Day 2 = Resource allocation (factors of production)
        3: ["government_health_inspection"],  # Day 3 = Economic systems
        4: ["bread_pastry_ppc"],  # Day 4 = Production possibilities curve (MOVED HERE)
        5: ["supplier_trade_comparative_advantage"],  # Day 5 = Comparative advantage and trade
        6: ["bread_vs_pastry_opportunity_cost"],  # Day 6 = Cost-benefit analysis (opportunity cost)
        7: ["bread_vs_pastry_opportunity_cost"]  # Day 7 = Marginal analysis and consumer choice
    }

    if day in day_to_events:
        event_ids = day_to_events[day]
        possible_events = [
            event for event in week1_events
            if event.id in event_ids
        ]
        if possible_events:
            return random.choice(possible_events)

    return None


week1_events = [
    Week1Event(
        id="morning_rush_scarcity",
        title="🚨 Sabah Yoğunluğu - Morning Rush Scarcity!",
        description="""
        **SCARCITY CRISIS at Anadolu Bakery!**

        It's 7 AM and the morning rush begins! You face the fundamental economic problem:

        **SCARCITY (KITLIK)**: You have unlimited customer demand but limited resources:
        - Only 8 hours until closing
        - Only 2 ovens working (your 3rd oven broke yesterday)
        - Only enough flour for 80 loaves
        - Only 1 experienced baker (you) + 1 apprentice

        **The Problem:** 120 customers want fresh bread, but you can only make 80 loaves today.

        Who gets the bread? How do you decide? This is scarcity forcing choice!
        """,
        day_range=(1, 1),  # Day 1 = Scarcity
        ap_topic="1.1_scarcity",
        economic_concepts=["scarcity", "unlimited_wants", "limited_resources", "choice"],
        scenario_data={
            "total_demand": 120,
            "production_capacity": 80,
            "limiting_factors": ["oven_capacity", "flour_shortage", "labor_hours"],
            "customer_types": {
                "regular_customers": 40,
                "morning_commuters": 50,
                "restaurant_orders": 30
            }
        },
        effects={"reputation_varies": True, "customer_loyalty": True},
        learning_objective="Understand that scarcity forces choices because wants exceed resources"
    ),

    Week1Event(
        id="production_factors_crisis",
        title="🏭 Üretim Faktörleri Krizi - Production Factors Crisis",
        description="""
        **ALL FOUR FACTORS OF PRODUCTION ARE THREATENED!**

        **LAND (Toprak):** Your flour supplier's wheat fields had a bad harvest - flour prices doubled!
        **LABOR (İşgücü):** Your skilled baker is sick and might be out for 3 days  
        **CAPITAL (Sermaye):** Your main oven is making strange noises and might break down
        **ENTREPRENEURSHIP (Girişimcilik):** YOU must decide which factor to secure first with limited money

        You have ₺500 available. Each solution costs:
        - Secure premium flour supply: ₺400
        - Hire temporary skilled baker: ₺300  
        - Emergency oven repair service: ₺350
        - All require your decision-making (entrepreneurship)

        Which factor of production do you prioritize?
        """,
        day_range=(2, 2),  # Day 2 = Resource allocation
        ap_topic="1.1_factors_of_production",
        economic_concepts=["land", "labor", "capital", "entrepreneurship", "factors_of_production"],
        scenario_data={
            "available_cash": 500,
            "factor_solutions": {
                "land": {"cost": 400, "urgency": "medium", "impact": "ingredient_quality"},
                "labor": {"cost": 300, "urgency": "high", "impact": "production_capacity"},
                "capital": {"cost": 350, "urgency": "high", "impact": "production_ability"},
                "entrepreneurship": {"cost": 0, "urgency": "constant", "impact": "all_decisions"}
            }
        },
        effects={"factor_choice_impacts_business": True},
        learning_objective="Identify the four factors of production and understand their critical roles"
    ),

    Week1Event(
        id="government_health_inspection",
        title="🏛️ Sağlık Müfettişi - Health Inspector Visits",
        description="""
        **ECONOMIC SYSTEM IN ACTION**

        A government health inspector arrives unexpectedly! This shows how Turkey's mixed economy works:

        **MARKET ECONOMY elements:** You still choose what to bake, set your recipes, decide hours
        **GOVERNMENT REGULATION elements:** Must follow health codes, get permits, pass inspections

        **New Requirements:**
        - Install hand-washing station: ₺200
        - Get food safety certificate: ₺150  
        - Temperature monitoring system: ₺100
        - Total compliance cost: ₺450

        **The Economic Question:** How does government regulation change your free market decisions?
        """,
        day_range=(3, 3),  # Day 3 = Economic systems
        ap_topic="1.2_economic_systems",
        economic_concepts=["market_economy", "mixed_economy", "government_regulation", "compliance_costs"],
        scenario_data={
            "system_type": "mixed_economy",
            "market_freedoms": ["product_choice", "recipe_decisions", "operating_hours"],
            "government_controls": ["health_standards", "safety_requirements", "licensing"],
            "compliance_costs": 450
        },
        effects={"system_understanding": True, "regulatory_costs": 450},
        learning_objective="Understand how mixed economies combine market freedom with government regulation"
    ),

    Week1Event(
        id="bread_pastry_ppc",
        title="📈 Üretim İmkânları - Production Possibilities Curve",
        description="""
        **YOUR BAKERY'S PRODUCTION POSSIBILITIES**

        With your current resources (8 hours, 2 ovens, flour stock), you face this production constraint:

        **Maximum Bread Only:** 20 loaves (0 pastries)
        **Maximum Pastries Only:** 0 loaves (10 pastries) 
        **Combination Options:**
        - 18 bread + 1 pastry
        - 16 bread + 2 pastries  
        - 10 bread + 5 pastries
        - 4 bread + 8 pastries

        **Why this ratio?** Each pastry requires double the time and oven space of bread!

        **PPC Analysis:**
        - Points ON the curve = Efficient (using all resources)
        - Points INSIDE = Inefficient (wasted resources)
        - Points OUTSIDE = Impossible (not enough resources)

        **Today's Question:** Where on your PPC will you produce, and what's the opportunity cost?
        """,
        day_range=(4, 4),  # Day 4 = PPC
        ap_topic="1.3_ppc",
        economic_concepts=["ppc", "efficiency", "opportunity_cost", "resource_allocation", "production_combinations"],
        scenario_data={
            "ppc_points": [
                {"bread": 20, "pastries": 0},
                {"bread": 18, "pastries": 1},
                {"bread": 16, "pastries": 2},
                {"bread": 10, "pastries": 5},
                {"bread": 4, "pastries": 8},
                {"bread": 0, "pastries": 10}
            ],
            "resources": {"hours": 8, "ovens": 2, "flour": "limited"}
        },
        effects={"ppc_choice_matters": True, "efficiency_tracked": True},
        learning_objective="Use PPC to understand production possibilities and opportunity cost trade-offs"
    ),

    Week1Event(
        id="supplier_trade_comparative_advantage",
        title="🤝 Tedarikçi Anlaşması - Supplier Trade Deal",
        description="""
        **COMPARATIVE ADVANTAGE OPPORTUNITY**

        A local börek specialist approaches you with a trade proposal:

        **YOUR BAKERY produces per hour:**
        - 10 bread loaves OR 5 pastries

        **THEIR SHOP produces per hour:**
        - 4 bread loaves OR 8 pastries

        **Trade Proposal:** They want to trade 16 pastries for 20 bread loaves

        **Analysis Questions:**
        - Who has absolute advantage in bread? In pastries?
        - Who has comparative advantage in bread? In pastries?
        - What's your opportunity cost of 1 bread? 1 pastry?
        - What's their opportunity cost of 1 bread? 1 pastry?
        - Should you accept this trade?
        """,
        day_range=(5, 5),  # Day 5 = Comparative advantage
        ap_topic="1.4_comparative_advantage",
        economic_concepts=["absolute_advantage", "comparative_advantage", "specialization", "trade",
                           "opportunity_cost"],
        scenario_data={
            "your_production": {"bread_per_hour": 10, "pastries_per_hour": 5},
            "their_production": {"bread_per_hour": 4, "pastries_per_hour": 8},
            "trade_offer": {"they_give": 16, "they_want": 20, "item_ratio": "0.8 pastries per bread"}
        },
        effects={"trade_decision_impacts": True, "specialization_benefits": True},
        learning_objective="Calculate comparative advantage and evaluate gains from trade"
    ),

    Week1Event(
        id="bread_vs_pastry_opportunity_cost",
        title="⏰ Ekmek mi Börek mi? - Bread or Pastry Opportunity Cost",
        description="""
        **OPPORTUNITY COST DECISION**

        You have exactly 6 hours of prime baking time remaining today. You must choose:

        **Option A: Focus on Bread (Ekmek)**
        - Can make 60 loaves
        - Profit per loaf: ₺2
        - Total profit: ₺120

        **Option B: Focus on Pastries (Börek)**  
        - Can make 30 pastries
        - Profit per pastry: ₺5
        - Total profit: ₺150

        **Option C: Mixed Production**
        - 30 loaves + 15 pastries
        - Total profit: ₺135

        **Remember:** Opportunity cost = value of your next best alternative!
        What do you choose and what do you give up?
        """,
        day_range=(6, 7),  # Days 6-7 = Cost-benefit and marginal analysis
        ap_topic="1.1_opportunity_cost",
        economic_concepts=["opportunity_cost", "trade_offs", "resource_allocation", "production_choice"],
        scenario_data={
            "time_available": 6,
            "bread_option": {"quantity": 60, "profit_per_unit": 2, "total_profit": 120},
            "pastry_option": {"quantity": 30, "profit_per_unit": 5, "total_profit": 150},
            "mixed_option": {"bread": 30, "pastries": 15, "total_profit": 135}
        },
        effects={"production_choice_matters": True, "profit_varies": True},
        learning_objective="Calculate opportunity cost as the value of the next best alternative forgone"
    )
]

def create_ppc_visualization_enhanced(business: BusinessState):
    """Enhanced PPC visualization with NEW 20 bread = 10 pastries constraint"""
    st.write("### 📈 Production Possibilities Curve - Üretim İmkanları Eğrisi")

    # Get PPC points from business (NEW: 0-20 bread, 0-10 pastries)
    ppc_points = business.get_ppc_points()
    ppc_bread = [p["bread"] for p in ppc_points]
    ppc_pastries = [p["pastries"] for p in ppc_points]

    fig = go.Figure()

    # PPC Curve (Max efficient frontier)
    fig.add_trace(go.Scatter(
        x=ppc_bread,
        y=ppc_pastries,
        mode='lines+markers',
        name='PPC Frontier',
        line=dict(color='blue', width=3),
        marker=dict(size=8, color='blue')
    ))

    # Current production point
    fig.add_trace(go.Scatter(
        x=[business.bread_production],
        y=[business.pastry_production],
        mode='markers',
        name='Current Production',
        marker=dict(color='red', size=15, symbol='star')
    ))

    # Add annotations for extremes
    fig.add_annotation(
        x=20, y=0,
        text="Max Bread (20 loaves)",
        showarrow=True, arrowhead=2
    )
    fig.add_annotation(
        x=0, y=10,
        text="Max Pastries (10 items)",
        showarrow=True, arrowhead=2
    )

    # Layout settings
    fig.update_layout(
        title="NEW Anadolu Bakery PPC: 20 Bread OR 10 Pastries",
        xaxis_title="Bread Production (Ekmek)",
        yaxis_title="Pastry Production (Börek)",
        height=400,
        showlegend=True,
        xaxis=dict(range=[0, 22]),  # Slightly more than max for better visualization
        yaxis=dict(range=[0, 11])
    )

    st.plotly_chart(fig, use_container_width=True)

    # === NEW Efficiency Analysis ===
    resources_used = business.bread_production + (business.pastry_production * 2)
    capacity = business.max_production_capacity
    efficiency = (resources_used / capacity) * 100

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Resource Units Used", f"{resources_used}/{capacity}")
    with col2:
        if resources_used == capacity:
            st.success("On PPC")
        elif resources_used < capacity:
            st.warning("Inside PPC")
        else:
            st.error("Outside PPC")
    with col3:
        st.metric("Efficiency", f"{efficiency:.1f}%")

    # Economic Interpretation
    st.write("**📚 NEW Economic Interpretation:**")
    if resources_used == capacity:
        st.success("✅ **Efficient Production**: All 20 resource units fully used.")
    elif resources_used < capacity:
        unused = capacity - resources_used
        st.warning(
            f"⚠️ **Inefficient**: {unused} unused units. Could make {unused} more bread or {unused // 2} more pastries.")
    else:
        st.error("❌ **Over Capacity**: Exceeds 20 resource unit limit!")


def show_week1_results():
    """Show comprehensive Week 1 results"""
    st.success("🎉 **Week 1 Complete! - Hafta 1 Tamamlandı!**")

    col1, col2 = st.columns(2)

    with col1:
        st.write("### 🍞 Bakery Performance")
        business = st.session_state.business

        profit_change = business.cash - 1000
        st.metric("Total Profit/Loss", f"₺{profit_change:.2f}")
        st.metric("Final Reputation", f"{business.reputation:.1f}%")
        st.metric("Daily Production", f"{business.daily_sales} items")

        if profit_change > 200:
            st.success("💰 Excellent business management!")
        elif profit_change > 0:
            st.warning("📈 Profitable but room for improvement")
        else:
            st.error("📉 Focus on economics principles for better results")

    with col2:
        st.write("### 🎓 Economics Mastery")
        progress = st.session_state.week1_progress

        st.metric("Questions Answered", st.session_state.questions_answered)
        st.metric("Points Earned", st.session_state.total_points)

        mastered_topics = sum(1 for score in progress.values() if score >= 3)
        st.metric("Topics Mastered", f"{mastered_topics}/6")

        # Detailed progress
        st.write("**Topic Breakdown:**")
        for topic, score in progress.items():
            topic_name = topic.replace("_", " ").title()
            if score >= 3:
                st.success(f"✅ {topic_name}")
            elif score >= 1:
                st.warning(f"🟡 {topic_name}")
            else:
                st.error(f"🔴 {topic_name}")

    # Week 2 readiness
    st.write("---")
    if mastered_topics >= 4 and profit_change > 0:
        st.success("🌟 **Ready for Week 2: Supply and Demand!**")
        st.write("You've mastered the fundamentals and can now learn about pricing, markets, and consumer behavior.")
        if st.button("🚀 Start Week 2", type="primary"):
            st.info(
                "Week 2 module coming soon! You'll learn supply/demand curves, market equilibrium, and price elasticity.")
    else:
        st.warning("📚 **Review Week 1 concepts before advancing**")
        st.write("Focus on mastering scarcity, opportunity cost, and PPC before moving to supply and demand.")


def business_setup_page():
    """Setup page focused on bakery business"""
    st.title("🍞 Anadolu Bakery Economics Simulator")
    st.write("**Learn AP Economics Week 1 through Turkish bakery management!**")

    # Learning objectives
    col1, col2 = st.columns([2, 1])

    with col1:
        st.write("### 📚 Week 1 Learning Objectives")

        objectives = [
            "**Day 1 - Scarcity (Kıtlık):** Experience resource limitations in daily bakery operations",
            "**Day 2 - Opportunity Cost (Fırsat Maliyeti):** Choose between bread and pastry production",
            "**Day 3 - PPC (Üretim İmkanları Eğrisi):** NEW constraint: 20 bread OR 10 pastries max",
            "**Day 4 - Production Factors (Üretim Faktörleri):** Manage land, labor, capital, entrepreneurship",
            "**Day 5 - Economic Systems (Ekonomik Sistemler):** Navigate market freedom vs regulation",
            "**Days 6-7 - Comparative Advantage (Karşılaştırmalı Üstünlük):** Make trade decisions"
        ]

        for obj in objectives:
            st.write(f"✅ {obj}")

        st.write("---")
        st.write("### 🏪 Your Bakery Profile")
        st.write(f"**Name:** {bakery_template['name']}")
        st.write(f"**Specialty:** {bakery_template['description']}")
        st.write(f"**NEW Production Limit:** 20 bread OR 10 pastries (1 pastry = 2 bread resources)")
        st.write(f"**Advantage:** {bakery_template['comparative_advantage']}")

        bakery_name = st.text_input("Customize bakery name:", value=bakery_template['name'])

    with col2:
        st.write("### 🎮 How It Works")
        st.info("""
**Week 1 Challenge:**
🎯 7 days, specific topics each day
📚 Real AP exam questions  
🍞 NEW PPC constraint: Each pastry = 2 bread units
📊 Track both business and learning progress

**NEW Key Features:**
- Day 1 = Scarcity only
- Day 3 = PPC with 20 bread OR 10 pastries
- Turkish vocabulary integration
- No pricing (Week 2 topic)
- Real business trade-offs

**Goal:** Master Week 1 through hands-on baking experience!
        """)

        st.write("### 🇹🇷 Cultural Integration")
        st.write("• Learn economics terms in Turkish")
        st.write("• Traditional bakery scenarios")
        st.write("• Real Turkish business context")

    if st.button("🚀 Start Your NEW Bakery Challenge!", type="primary", key="start_bakery"):
        # Initialize bakery business
        st.session_state.business = BusinessState(
            name=bakery_name,
            type="bakery",
            fixed_costs=bakery_template['fixed_costs'],
            variable_cost=bakery_template['variable_cost'],
            inventory=bakery_template['inventory']
        )
        st.session_state.simulation_mode = True
        st.session_state.business_history = []
        st.session_state.vocabulary_unlocked = []
        st.rerun()


def main():
    """Main application"""

    # Sidebar
    with st.sidebar:
        st.write("## 🍞 Anadolu Bakery")
        st.write("**Week 1 Economics Simulator**")
        st.write("**NEW: 20 bread OR 10 pastries max!**")

        if st.session_state.simulation_mode and st.session_state.business:
            business = st.session_state.business
            st.success(f"🏪 {business.name}")
            st.write(f"**Day {business.day}/7**")
            st.write(f"💰 Cash: ₺{business.cash:.2f}")
            st.write(f"⭐ Reputation: {business.reputation:.1f}%")

            st.write("---")
            st.write("### 📚 Quick Reference")
            if st.session_state.vocabulary_unlocked:
                for term_key in st.session_state.vocabulary_unlocked[-3:]:  # Show last 3 unlocked
                    if term_key in vocabulary_terms:
                        term = vocabulary_terms[term_key]
                        st.write(f"**{term['turkish']}** = {term['english']}")

            if st.button("🔄 Restart", key="restart"):
                for key in ['business', 'current_event', 'awaiting_answer', 'business_history', 'vocabulary_unlocked']:
                    if key in st.session_state:
                        del st.session_state[key]
                st.session_state.simulation_mode = False
                st.rerun()
        else:
            st.info("Ready to learn economics through Turkish bakery management?")

    # Main content
    if st.session_state.simulation_mode:
        if st.session_state.business is None:
            business_setup_page()
        else:
            business_simulation_page()
    else:
        business_setup_page()


if __name__ == "__main__":
    main()