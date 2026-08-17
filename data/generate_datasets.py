"""
Dataset Generator for Dynamic Pricing Engine.
Generates realistic, physically grounded synthetic historical data for 4 domains with fixed seeds.
"""

import os
import numpy as np
import pandas as pd

RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

DATA_DIR = os.path.dirname(os.path.abspath(__file__))


def generate_hotel_dataset(n_samples=2500):
    np.random.seed(RANDOM_SEED)
    hotels = [
        ("Grand Palace Hotel", "Deluxe", 5000, 50),
        ("Grand Palace Hotel", "Executive Suite", 9000, 20),
        ("Sea Breeze Resort", "Ocean View", 6500, 40),
        ("Sea Breeze Resort", "Standard Room", 3800, 60),
        ("Urban Hub Suites", "Studio Room", 3200, 80),
        ("Urban Hub Suites", "Penthouse", 12000, 10),
        ("Mountain Bliss Lodge", "Alpine Chalet", 7500, 25),
        ("City Central Inn", "Economy Twin", 2400, 100),
    ]

    seasons = ["Low", "Regular", "Peak", "Holiday"]
    season_multipliers = {"Low": 0.8, "Regular": 1.0, "Peak": 1.35, "Holiday": 1.6}
    customer_types = ["Budget", "Business", "Leisure", "Luxury"]
    customer_sensitivities = {"Budget": 1.5, "Business": 0.4, "Leisure": 0.9, "Luxury": 0.2}

    records = []
    events_pool = ["Normal Day", "Weekend", "Holiday", "Festival", "Concert", "Major Event"]
    event_weights = [0.65, 0.15, 0.08, 0.05, 0.04, 0.03]
    event_mult_map = {"Normal Day": 1.0, "Weekend": 1.15, "Holiday": 1.30, "Festival": 1.45, "Concert": 1.35, "Major Event": 1.55}

    for i in range(n_samples):
        hotel, room_type, base_price, total_rooms = hotels[np.random.choice(len(hotels))]
        season = np.random.choice(seasons, p=[0.25, 0.45, 0.2, 0.1])
        s_mult = season_multipliers[season]
        
        is_weekend = int(np.random.choice([0, 1], p=[0.7, 0.3]))
        days_until_checkin = int(np.random.exponential(scale=12)) + 1
        days_until_checkin = min(days_until_checkin, 60)
        
        # Special Event
        if is_weekend and np.random.rand() < 0.25:
            special_event = np.random.choice(["Concert", "Major Event", "Festival"])
        elif np.random.rand() < 0.15:
            special_event = np.random.choice(["Holiday", "Festival"])
        else:
            special_event = "Weekend" if is_weekend else "Normal Day"
        event_multiplier = event_mult_map[special_event]

        # Customer Behaviour
        cust_type = np.random.choice(customer_types, p=[0.3, 0.3, 0.3, 0.1])
        cust_sens = customer_sensitivities[cust_type]
        price_sensitivity = round(float(cust_sens + np.random.normal(0, 0.05)), 2)
        purchase_frequency = round(float(np.random.gamma(shape=2.5, scale=1.5) if cust_type in ["Business", "Luxury"] else np.random.gamma(shape=1.5, scale=1.0)), 1)
        
        # Booking velocity
        booking_velocity = np.random.poisson(lam=4 if is_weekend or s_mult > 1.0 or event_multiplier > 1.1 else 2) + 0.5
        
        # Occupancy increases as check-in approaches and during events
        base_occ = 0.55 + (0.2 if is_weekend else 0.0) + (0.15 * (s_mult - 1.0)) + (0.12 * (event_multiplier - 1.0)) - (0.005 * days_until_checkin)
        occupancy_rate = np.clip(np.random.normal(loc=base_occ, scale=0.12), 0.1, 0.98)
        available_rooms = max(1, int(round(total_rooms * (1.0 - occupancy_rate))))
        
        # Competitor pricing
        comp_noise = np.random.normal(loc=0.0, scale=0.06)
        competitor_price = round(base_price * s_mult * event_multiplier * (1.0 + (occupancy_rate - 0.5) * 0.4) * (1.0 + comp_noise), -1)
        
        # Offered price
        current_price = round(base_price * (1.0 + (occupancy_rate - 0.5) * 0.35) * (1.0 + np.random.normal(0, 0.04)), -1)
        
        price_ratio = competitor_price / max(current_price, 1)
        urgency_factor = max(0, (30 - days_until_checkin) / 30.0)
        
        # Demand score calculation incorporating customer behaviour & special events
        demand_score = (
            32.0
            + (occupancy_rate * 28.0)
            + ((price_ratio - 1.0) * 22.0)
            + (s_mult - 1.0) * 18.0
            + (event_multiplier - 1.0) * 20.0
            + (is_weekend * 6.0)
            + (urgency_factor * 8.0)
            + (booking_velocity * 1.8)
            - (price_sensitivity * 5.5)
            + (min(purchase_frequency, 10) * 0.8)
            + np.random.normal(0, 3.0)
        )
        demand_score = float(np.clip(demand_score, 5.0, 100.0))
        
        # Realized conversion probability
        conversion_rate = round(float(np.clip(0.15 + (demand_score / 160.0) - (price_sensitivity * 0.06), 0.02, 0.95)), 3)
        units_booked = int(np.random.binomial(n=max(1, int(booking_velocity * 3)), p=conversion_rate))
        units_booked = min(units_booked, available_rooms)

        records.append({
            "domain": "hotel",
            "item_id": f"HTL-{i%8+1:02d}",
            "item_name": hotel,
            "sub_type": room_type,
            "base_price": float(base_price),
            "current_price": float(current_price),
            "competitor_price": float(competitor_price),
            "price_ratio": round(float(price_ratio), 3),
            "total_capacity": int(total_rooms),
            "inventory_remaining": int(available_rooms),
            "inventory_ratio": round(float(available_rooms / total_rooms), 3),
            "occupancy_rate": round(float(occupancy_rate), 3),
            "days_remaining": int(days_until_checkin),
            "is_weekend": int(is_weekend),
            "season": season,
            "season_multiplier": float(s_mult),
            "special_event": special_event,
            "event_multiplier": float(event_multiplier),
            "customer_segment": cust_type,
            "price_sensitivity": float(price_sensitivity),
            "purchase_frequency": float(purchase_frequency),
            "conversion_rate": float(conversion_rate),
            "booking_velocity": round(float(booking_velocity), 2),
            "demand_score": round(demand_score, 2),
            "units_booked": int(units_booked)
        })

    df = pd.DataFrame(records)
    csv_path = os.path.join(DATA_DIR, "hotels.csv")
    df.to_csv(csv_path, index=False)
    print(f"[Dataset] Generated {len(df)} records in {csv_path}")
    return df


def generate_product_dataset(n_samples=2500):
    np.random.seed(RANDOM_SEED + 1)
    products = [
        ("Noise-Cancelling Headphones Pro", "Electronics", 4500, 150),
        ("Ultra HD 4K Monitor 27-inch", "Electronics", 18500, 45),
        ("Ergonomic Mesh Office Chair", "Furniture", 8900, 60),
        ("Organic Fairtrade Coffee 1kg", "Grocery", 1200, 300),
        ("Smart Fitness Tracker Band", "Wearables", 2800, 200),
        ("Hydro Stainless Thermal Flask", "Home & Kitchen", 1100, 250),
        ("Pro Gaming Mechanical Keyboard", "Gaming", 5200, 80),
        ("Premium Running Shoes", "Apparel", 3900, 110),
    ]

    seasons = ["Regular", "Festive Sale", "Summer Off-peak", "Year End"]
    season_multipliers = {"Regular": 1.0, "Festive Sale": 1.4, "Summer Off-peak": 0.85, "Year End": 1.3}
    customer_types = ["Bargain Hunter", "Prime Member", "Impulse Buyer", "Loyal Customer"]
    customer_sensitivities = {"Bargain Hunter": 1.6, "Prime Member": 0.7, "Impulse Buyer": 0.4, "Loyal Customer": 0.5}

    events_pool = ["Normal Day", "Weekend", "Holiday", "Festival", "Flash Deal", "Major Event"]
    event_mult_map = {"Normal Day": 1.0, "Weekend": 1.10, "Holiday": 1.25, "Festival": 1.40, "Flash Deal": 1.35, "Major Event": 1.50}

    records = []
    for i in range(n_samples):
        prod_name, category, base_price, max_stock = products[np.random.choice(len(products))]
        season = np.random.choice(seasons, p=[0.5, 0.2, 0.15, 0.15])
        s_mult = season_multipliers[season]
        
        is_promo = int(np.random.choice([0, 1], p=[0.75, 0.25]))
        days_to_restock = int(np.random.randint(1, 45))
        
        # Special Event
        if is_promo:
            special_event = "Flash Deal" if np.random.rand() < 0.6 else "Festival"
        elif season in ["Festive Sale", "Year End"]:
            special_event = "Festival" if np.random.rand() < 0.5 else "Major Event"
        else:
            special_event = "Weekend" if np.random.rand() < 0.3 else "Normal Day"
        event_multiplier = event_mult_map.get(special_event, 1.0)

        # Customer Behaviour
        cust_type = np.random.choice(customer_types, p=[0.35, 0.3, 0.2, 0.15])
        cust_sens = customer_sensitivities[cust_type]
        price_sensitivity = round(float(cust_sens + np.random.normal(0, 0.05)), 2)
        purchase_frequency = round(float(np.random.gamma(shape=3.0, scale=1.8) if cust_type in ["Prime Member", "Loyal Customer"] else np.random.gamma(shape=1.2, scale=1.0)), 1)

        sales_velocity = np.random.poisson(lam=6 if season in ["Festive Sale", "Year End"] or event_multiplier > 1.2 else 3) + 0.5
        stock_ratio = np.clip(np.random.beta(a=2.5, b=2.0), 0.05, 1.0)
        inventory_remaining = max(1, int(round(max_stock * stock_ratio)))
        
        comp_noise = np.random.normal(loc=0.0, scale=0.05)
        competitor_price = round(base_price * event_multiplier * (1.0 + comp_noise) * (0.95 if is_promo else 1.02), -1)
        current_price = round(base_price * (1.0 + np.random.normal(0, 0.03)), -1)
        
        price_ratio = competitor_price / max(current_price, 1)
        scarcity = 1.0 - (inventory_remaining / max_stock)
        
        demand_score = (
            38.0
            + ((price_ratio - 1.0) * 26.0)
            + (s_mult - 1.0) * 20.0
            + (event_multiplier - 1.0) * 22.0
            + (is_promo * 8.0)
            + (scarcity * 14.0)
            + (sales_velocity * 1.5)
            - (price_sensitivity * 5.0)
            + (min(purchase_frequency, 12) * 0.7)
            + np.random.normal(0, 3.0)
        )
        demand_score = float(np.clip(demand_score, 5.0, 100.0))
        
        conversion_rate = round(float(np.clip(0.18 + (demand_score / 170.0) - (price_sensitivity * 0.05), 0.05, 0.95)), 3)
        units_booked = int(np.random.binomial(n=max(1, int(sales_velocity * 2)), p=conversion_rate))
        units_booked = min(units_booked, inventory_remaining)

        records.append({
            "domain": "product",
            "item_id": f"PRD-{i%8+1:02d}",
            "item_name": prod_name,
            "sub_type": category,
            "base_price": float(base_price),
            "current_price": float(current_price),
            "competitor_price": float(competitor_price),
            "price_ratio": round(float(price_ratio), 3),
            "total_capacity": int(max_stock),
            "inventory_remaining": int(inventory_remaining),
            "inventory_ratio": round(float(inventory_remaining / max_stock), 3),
            "occupancy_rate": round(float(1.0 - inventory_remaining/max_stock), 3),
            "days_remaining": int(days_to_restock),
            "is_weekend": int(is_promo),
            "season": season,
            "season_multiplier": float(s_mult),
            "special_event": special_event,
            "event_multiplier": float(event_multiplier),
            "customer_segment": cust_type,
            "price_sensitivity": float(price_sensitivity),
            "purchase_frequency": float(purchase_frequency),
            "conversion_rate": float(conversion_rate),
            "booking_velocity": round(float(sales_velocity), 2),
            "demand_score": round(demand_score, 2),
            "units_booked": int(units_booked)
        })

    df = pd.DataFrame(records)
    csv_path = os.path.join(DATA_DIR, "products.csv")
    df.to_csv(csv_path, index=False)
    print(f"[Dataset] Generated {len(df)} records in {csv_path}")
    return df


def generate_flight_dataset(n_samples=2500):
    np.random.seed(RANDOM_SEED + 2)
    flights = [
        ("SkyWings 6E-204", "DEL -> BOM", 5500, 180),
        ("SkyWings 6E-512", "BLR -> DEL", 6200, 180),
        ("AeroIndia AI-801", "BOM -> GOA", 4200, 150),
        ("AeroIndia AI-303", "DEL -> DXB", 14500, 220),
        ("JetExpress 9W-110", "HYD -> MAA", 3600, 140),
        ("JetExpress 9W-445", "BOM -> CCU", 5800, 180),
        ("Vistara Line UK-992", "DEL -> BLR", 6800, 160),
        ("Vistara Line UK-821", "MAA -> DEL", 6400, 160),
    ]

    seasons = ["Low Traffic", "Standard", "Festival Surge", "Vacation Peak"]
    season_multipliers = {"Low Traffic": 0.85, "Standard": 1.0, "Festival Surge": 1.45, "Vacation Peak": 1.3}
    customer_types = ["Corporate Traveler", "Leisure Flyer", "Last-minute Rush", "Student Traveler"]
    customer_sensitivities = {"Corporate Traveler": 0.25, "Leisure Flyer": 1.1, "Last-minute Rush": 0.15, "Student Traveler": 1.4}

    events_pool = ["Normal Day", "Weekend", "Holiday", "Festival", "Concert", "Major Event"]
    event_mult_map = {"Normal Day": 1.0, "Weekend": 1.15, "Holiday": 1.35, "Festival": 1.50, "Concert": 1.30, "Major Event": 1.55}

    records = []
    for i in range(n_samples):
        flight_name, route, base_fare, seat_capacity = flights[np.random.choice(len(flights))]
        season = np.random.choice(seasons, p=[0.2, 0.45, 0.2, 0.15])
        s_mult = season_multipliers[season]
        
        days_until_departure = int(np.random.exponential(scale=10)) + 1
        days_until_departure = min(days_until_departure, 45)
        is_weekend = int(np.random.choice([0, 1], p=[0.65, 0.35]))
        
        # Special Event
        if season == "Festival Surge" or np.random.rand() < 0.12:
            special_event = np.random.choice(["Festival", "Holiday", "Major Event"])
        elif is_weekend:
            special_event = "Weekend"
        else:
            special_event = "Normal Day"
        event_multiplier = event_mult_map.get(special_event, 1.0)

        # Customer Behaviour
        cust_type = np.random.choice(customer_types, p=[0.35, 0.35, 0.15, 0.15])
        cust_sens = customer_sensitivities[cust_type]
        price_sensitivity = round(float(cust_sens + np.random.normal(0, 0.04)), 2)
        purchase_frequency = round(float(np.random.gamma(shape=4.0, scale=2.0) if cust_type == "Corporate Traveler" else np.random.gamma(shape=1.2, scale=1.0)), 1)

        # Flight seats fill rapidly as days decrease
        urgency = (45 - days_until_departure) / 45.0
        load_factor = np.clip(0.4 + (urgency * 0.45) + (event_multiplier - 1.0)*0.15 + np.random.normal(0, 0.1), 0.15, 0.98)
        seats_remaining = max(1, int(round(seat_capacity * (1.0 - load_factor))))
        
        booking_velocity = np.random.poisson(lam=7 if days_until_departure <= 5 or event_multiplier > 1.2 else 3) + 0.5
        
        comp_noise = np.random.normal(loc=0.0, scale=0.07)
        competitor_price = round(base_fare * s_mult * event_multiplier * (1.0 + (load_factor - 0.4) * 0.6) * (1.0 + comp_noise), -1)
        current_price = round(base_fare * (1.0 + (load_factor - 0.4) * 0.5) * (1.0 + np.random.normal(0, 0.04)), -1)
        
        price_ratio = competitor_price / max(current_price, 1)
        
        demand_score = (
            28.0
            + (load_factor * 32.0)
            + ((price_ratio - 1.0) * 26.0)
            + (s_mult - 1.0) * 22.0
            + (event_multiplier - 1.0) * 24.0
            + (urgency * 12.0)
            + (booking_velocity * 1.5)
            - (price_sensitivity * 6.5)
            + (min(purchase_frequency, 15) * 0.6)
            + np.random.normal(0, 3.0)
        )
        demand_score = float(np.clip(demand_score, 5.0, 100.0))
        
        conversion_rate = round(float(np.clip(0.12 + (demand_score / 150.0) - (price_sensitivity * 0.05), 0.04, 0.96)), 3)
        units_booked = int(np.random.binomial(n=max(1, int(booking_velocity * 2)), p=conversion_rate))
        units_booked = min(units_booked, seats_remaining)

        records.append({
            "domain": "flight",
            "item_id": f"FLT-{i%8+1:02d}",
            "item_name": flight_name,
            "sub_type": route,
            "base_price": float(base_fare),
            "current_price": float(current_price),
            "competitor_price": float(competitor_price),
            "price_ratio": round(float(price_ratio), 3),
            "total_capacity": int(seat_capacity),
            "inventory_remaining": int(seats_remaining),
            "inventory_ratio": round(float(seats_remaining / seat_capacity), 3),
            "occupancy_rate": round(float(load_factor), 3),
            "days_remaining": int(days_until_departure),
            "is_weekend": int(is_weekend),
            "season": season,
            "season_multiplier": float(s_mult),
            "special_event": special_event,
            "event_multiplier": float(event_multiplier),
            "customer_segment": cust_type,
            "price_sensitivity": float(price_sensitivity),
            "purchase_frequency": float(purchase_frequency),
            "conversion_rate": float(conversion_rate),
            "booking_velocity": round(float(booking_velocity), 2),
            "demand_score": round(demand_score, 2),
            "units_booked": int(units_booked)
        })

    df = pd.DataFrame(records)
    csv_path = os.path.join(DATA_DIR, "flights.csv")
    df.to_csv(csv_path, index=False)
    print(f"[Dataset] Generated {len(df)} records in {csv_path}")
    return df


def generate_travel_package_dataset(n_samples=2500):
    np.random.seed(RANDOM_SEED + 3)
    packages = [
        ("Goa Beach & Nightlife Getaway 4D3N", "Coastal/Leisure", 16500, 30),
        ("Kashmir Paradise Valley Tour 6D5N", "Hills/Scenic", 28000, 20),
        ("Golden Triangle Heritage 5D4N", "Cultural/Heritage", 21000, 25),
        ("Kerala Backwaters & Tea Hills 5D4N", "Nature/Wellness", 19500, 35),
        ("Dubai Extravaganza & Safari 5D4N", "International Tour", 45000, 15),
        ("Himachal Adventure & Treks 6D5N", "Adventure/Sports", 17800, 25),
        ("Andaman Island Reef Explorer 5D4N", "Island/Diving", 32000, 18),
        ("Rajasthan Royal Palaces Safari 4D3N", "Heritage/Luxury", 24000, 22),
    ]

    seasons = ["Monsoon (Low)", "Autumn Regular", "Winter Peak", "Spring Festive"]
    season_multipliers = {"Monsoon (Low)": 0.75, "Autumn Regular": 1.0, "Winter Peak": 1.5, "Spring Festive": 1.25}
    customer_types = ["Family Group", "Honeymooners", "Solo Backpacker", "Corporate Retreat"]
    customer_sensitivities = {"Family Group": 0.9, "Honeymooners": 0.3, "Solo Backpacker": 1.3, "Corporate Retreat": 0.4}

    events_pool = ["Normal Day", "Weekend", "Holiday", "Festival", "Concert", "Major Event"]
    event_mult_map = {"Normal Day": 1.0, "Weekend": 1.15, "Holiday": 1.35, "Festival": 1.45, "Concert": 1.25, "Major Event": 1.50}

    records = []
    for i in range(n_samples):
        pkg_name, theme, base_cost, max_slots = packages[np.random.choice(len(packages))]
        season = np.random.choice(seasons, p=[0.2, 0.4, 0.25, 0.15])
        s_mult = season_multipliers[season]
        
        days_until_tour = int(np.random.exponential(scale=18)) + 3
        days_until_tour = min(days_until_tour, 60)
        is_holiday = int(np.random.choice([0, 1], p=[0.7, 0.3]))
        
        # Special Event
        if is_holiday:
            special_event = "Holiday" if np.random.rand() < 0.6 else "Festival"
        elif season in ["Winter Peak", "Spring Festive"]:
            special_event = "Festival" if np.random.rand() < 0.4 else "Major Event"
        else:
            special_event = "Normal Day"
        event_multiplier = event_mult_map.get(special_event, 1.0)

        # Customer Behaviour
        cust_type = np.random.choice(customer_types, p=[0.4, 0.3, 0.15, 0.15])
        cust_sens = customer_sensitivities[cust_type]
        price_sensitivity = round(float(cust_sens + np.random.normal(0, 0.04)), 2)
        purchase_frequency = round(float(np.random.gamma(shape=1.5, scale=1.0)), 1)

        urgency = (60 - days_until_tour) / 60.0
        booking_ratio = np.clip(0.35 + (urgency * 0.4) + (s_mult - 1.0)*0.2 + (event_multiplier - 1.0)*0.15 + np.random.normal(0, 0.1), 0.05, 0.95)
        slots_remaining = max(1, int(round(max_slots * (1.0 - booking_ratio))))
        
        velocity = np.random.poisson(lam=3 if s_mult > 1.1 or event_multiplier > 1.2 else 1) + 0.3
        
        comp_noise = np.random.normal(loc=0.0, scale=0.06)
        competitor_price = round(base_cost * s_mult * event_multiplier * (1.0 + (booking_ratio - 0.5) * 0.3) * (1.0 + comp_noise), -2)
        current_price = round(base_cost * (1.0 + (booking_ratio - 0.5) * 0.25) * (1.0 + np.random.normal(0, 0.03)), -2)
        
        price_ratio = competitor_price / max(current_price, 1)
        
        demand_score = (
            30.0
            + (booking_ratio * 28.0)
            + ((price_ratio - 1.0) * 24.0)
            + (s_mult - 1.0) * 22.0
            + (event_multiplier - 1.0) * 22.0
            + (is_holiday * 8.0)
            + (velocity * 2.2)
            - (price_sensitivity * 5.8)
            + (min(purchase_frequency, 8) * 0.7)
            + np.random.normal(0, 3.0)
        )
        demand_score = float(np.clip(demand_score, 5.0, 100.0))
        
        conversion_rate = round(float(np.clip(0.14 + (demand_score / 150.0) - (price_sensitivity * 0.05), 0.03, 0.92)), 3)
        units_booked = int(np.random.binomial(n=max(1, int(velocity * 2)), p=conversion_rate))
        units_booked = min(units_booked, slots_remaining)

        records.append({
            "domain": "travel_package",
            "item_id": f"PKG-{i%8+1:02d}",
            "item_name": pkg_name,
            "sub_type": theme,
            "base_price": float(base_cost),
            "current_price": float(current_price),
            "competitor_price": float(competitor_price),
            "price_ratio": round(float(price_ratio), 3),
            "total_capacity": int(max_slots),
            "inventory_remaining": int(slots_remaining),
            "inventory_ratio": round(float(slots_remaining / max_slots), 3),
            "occupancy_rate": round(float(booking_ratio), 3),
            "days_remaining": int(days_until_tour),
            "is_weekend": int(is_holiday),
            "season": season,
            "season_multiplier": float(s_mult),
            "special_event": special_event,
            "event_multiplier": float(event_multiplier),
            "customer_segment": cust_type,
            "price_sensitivity": float(price_sensitivity),
            "purchase_frequency": float(purchase_frequency),
            "conversion_rate": float(conversion_rate),
            "booking_velocity": round(float(velocity), 2),
            "demand_score": round(demand_score, 2),
            "units_booked": int(units_booked)
        })

    df = pd.DataFrame(records)
    csv_path = os.path.join(DATA_DIR, "travel_packages.csv")
    df.to_csv(csv_path, index=False)
    print(f"[Dataset] Generated {len(df)} records in {csv_path}")
    return df


def generate_combined_dataset():
    """Combines all 4 domain datasets into a unified dataset for multi-domain ML training."""
    hotels_df = pd.read_csv(os.path.join(DATA_DIR, "hotels.csv"))
    prods_df = pd.read_csv(os.path.join(DATA_DIR, "products.csv"))
    flts_df = pd.read_csv(os.path.join(DATA_DIR, "flights.csv"))
    pkgs_df = pd.read_csv(os.path.join(DATA_DIR, "travel_packages.csv"))

    combined_df = pd.concat([hotels_df, prods_df, flts_df, pkgs_df], ignore_index=True)
    combined_path = os.path.join(DATA_DIR, "combined_demand_training.csv")
    combined_df.to_csv(combined_path, index=False)
    print(f"[Dataset] Created combined multi-domain dataset ({len(combined_df)} records across 4 domains) at {combined_path}")
    return combined_df


def generate_all():
    os.makedirs(DATA_DIR, exist_ok=True)
    generate_hotel_dataset()
    generate_product_dataset()
    generate_flight_dataset()
    generate_travel_package_dataset()
    generate_combined_dataset()
    print("[Dataset] All 4 domain datasets and combined training dataset generated successfully with seed 42.")


if __name__ == "__main__":
    generate_all()

