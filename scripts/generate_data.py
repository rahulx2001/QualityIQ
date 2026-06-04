"""
Generate 10,000 synthetic product quality tickets with controlled patterns.
Patterns embedded: anomaly spikes, regional clusters, component failure trends.
"""
import random
import pandas as pd
from datetime import datetime, timedelta
import hashlib
import os

random.seed(42)

# ── Product catalog ──
PRODUCTS = {
    "WM-X200": {"name": "AquaWash X200", "category": "Washing Machine", "components": ["Motor", "Drum", "PCB", "Water Inlet Valve", "Door Lock", "Drain Pump"], "price": 28000},
    "WM-X500": {"name": "AquaWash X500 Pro", "category": "Washing Machine", "components": ["Motor", "Drum", "PCB", "Water Inlet Valve", "Door Lock", "Drain Pump", "Steam Unit"], "price": 42000},
    "AC-C300": {"name": "CoolBreeze C300", "category": "Air Conditioner", "components": ["Compressor", "Fan Motor", "PCB", "Thermostat", "Condenser Coil", "Refrigerant Line"], "price": 35000},
    "AC-C700": {"name": "CoolBreeze C700 Inverter", "category": "Air Conditioner", "components": ["Inverter Compressor", "Fan Motor", "PCB", "Thermostat", "Condenser Coil", "Wi-Fi Module"], "price": 55000},
    "REF-F400": {"name": "FrostKing F400", "category": "Refrigerator", "components": ["Compressor", "Thermostat", "Door Seal", "Fan Motor", "PCB", "Ice Maker"], "price": 32000},
    "REF-F800": {"name": "FrostKing F800 Double Door", "category": "Refrigerator", "components": ["Compressor", "Thermostat", "Door Seal", "Fan Motor", "PCB", "Ice Maker", "Water Dispenser"], "price": 58000},
    "MW-M100": {"name": "HeatWave M100", "category": "Microwave", "components": ["Magnetron", "Turntable Motor", "PCB", "Door Switch", "Transformer"], "price": 8000},
    "DW-D200": {"name": "SparkClean D200", "category": "Dishwasher", "components": ["Spray Arm", "Drain Pump", "PCB", "Door Latch", "Heating Element", "Water Inlet Valve"], "price": 30000},
    "TV-T500": {"name": "VisionMax T500 4K", "category": "Smart TV", "components": ["Display Panel", "PCB", "Power Supply", "LED Backlight", "Wi-Fi Module", "Speaker"], "price": 45000},
    "PH-P900": {"name": "TechPhone P900", "category": "Smartphone", "components": ["Battery", "Display", "Charging Port", "Speaker", "Camera Module", "Motherboard"], "price": 22000},
}

REGIONS = ["North", "South", "East", "West", "Central"]
REGION_CITIES = {
    "North": ["Delhi", "Chandigarh", "Lucknow", "Jaipur"],
    "South": ["Bangalore", "Chennai", "Hyderabad", "Kochi"],
    "East": ["Kolkata", "Bhubaneswar", "Patna", "Guwahati"],
    "West": ["Mumbai", "Pune", "Ahmedabad", "Surat"],
    "Central": ["Bhopal", "Nagpur", "Indore", "Raipur"],
}
SOURCES = ["Email", "Phone", "App", "Social Media", "Service Center", "Website Chat"]
SEVERITIES = ["Low", "Medium", "Critical"]

# ── Complaint templates (100+ variations) ──
COMPLAINT_TEMPLATES = {
    "Motor": [
        "The motor in my {product} is making a loud grinding noise whenever it runs. Started about {days} days ago.",
        "Motor has completely stopped working in my {product}. No spin cycle at all. Unit is {age} months old.",
        "Unusual vibration coming from the motor area of my {product}. The whole unit shakes during operation.",
        "Motor overheats after running for just 10 minutes. I can smell burning from my {product}.",
        "The motor in my {product} makes a high-pitched whining sound. Getting worse every day.",
        "Motor starts and stops intermittently in my {product}. Sometimes works fine, sometimes doesn't spin at all.",
        "Terrible rattling noise from the motor when my {product} is on high speed. Neighbors can hear it.",
        "My {product} motor seized up completely after a power outage. Won't turn on now.",
        "The motor runs but very slowly. My {product} takes 3x longer to complete a cycle now.",
        "Smoke coming from motor area of {product} during last use. Immediately unplugged. Very concerned about safety.",
    ],
    "Compressor": [
        "Compressor in my {product} runs constantly but doesn't cool. Electricity bill has doubled.",
        "Loud clicking noise from the compressor of my {product} every few minutes. Very annoying at night.",
        "My {product} compressor stopped working entirely. Food is spoiling. Need urgent fix.",
        "Compressor makes a humming sound but doesn't start properly. {product} barely cools.",
        "The compressor in my {product} trips the circuit breaker every time it kicks in.",
        "My {product} compressor cycles on and off every 2 minutes. Constant clicking sound.",
        "Compressor is leaking some kind of oil/fluid underneath my {product}. Noticed a puddle.",
        "After the recent voltage fluctuation, the compressor in my {product} won't start at all.",
        "The compressor runs hot to the touch on my {product}. I'm worried about fire risk.",
        "Strange gurgling/bubbling noise from compressor area. {product} not cooling to set temperature.",
    ],
    "PCB": [
        "The control panel on my {product} is completely unresponsive. No buttons work at all.",
        "Display showing error code E5 on my {product}. Can't clear it even after restart.",
        "My {product} keeps resetting itself randomly. Programs stop mid-cycle and restart.",
        "The digital display on my {product} is flickering and showing garbled text.",
        "Control board failure in my {product}. It turns on but doesn't respond to any input.",
        "My {product} shows error F3 and beeps continuously. Had to unplug it.",
        "The touchscreen on my {product} has dead zones. Can't select certain programs.",
        "After a power surge, the PCB in my {product} seems fried. Burning smell from the back.",
        "My {product} randomly changes settings on its own. Temperature keeps resetting.",
        "The timer on my {product} is completely wrong. Shows 30 min but runs for 2 hours.",
    ],
    "Battery": [
        "My {product} battery drains from 100% to 0% in just 3 hours. Barely lasts half a day.",
        "Phone battery swelling — the back cover is popping out on my {product}. Safety concern!",
        "Battery gets extremely hot during charging. My {product} is too hot to hold.",
        "{product} won't charge past 80%. Battery seems stuck. Tried multiple chargers.",
        "My {product} shuts down randomly at 30% battery. Battery calibration seems off.",
        "Battery health dropped to 65% in just {age} months. {product} is basically unusable.",
        "Charging takes 6+ hours for my {product}. Used to take 2 hours when new.",
        "My {product} dies instantly when unplugged, even showing 50% charge.",
        "Battery overheating during normal use, not even charging. {product} gets very hot in pocket.",
        "Fast charging stopped working on my {product} about {days} days ago. Only slow charges now.",
    ],
    "Display": [
        "Dead pixels appearing on my {product} screen. Started with 2, now there are about 15.",
        "Screen flickering constantly on my {product}. Gives me a headache.",
        "My {product} display has a yellow tint on one side. Colors look completely off.",
        "Touch screen stops responding after {days} minutes of use. Have to restart my {product}.",
        "Green line appeared vertically on my {product} screen. Getting wider over time.",
        "Display cracked internally on {product} — no external damage but screen is shattered inside.",
        "Screen brightness fluctuates randomly on my {product}. Goes dim then bright repeatedly.",
        "My {product} screen has burn-in/ghost images from the home screen permanently visible.",
        "The display on my {product} turns off randomly and won't come back without a hard reset.",
        "Color bleeding around the edges of my {product} display. Looks like watercolor stains.",
    ],
    "Door Seal": [
        "Water leaking from the door of my {product} every wash cycle. Floor gets soaked.",
        "The rubber seal on my {product} door has mold growing on it despite regular cleaning.",
        "Door seal is torn on my {product}. Water drips out during operation.",
        "My {product} door doesn't close properly anymore. The seal seems loose or misaligned.",
        "Foul smell coming from the door seal area of my {product}. Cleaned it but smell persists.",
    ],
    "Thermostat": [
        "Temperature in my {product} fluctuates wildly. Set to 4°C but ranges from 0 to 10.",
        "My {product} is freezing everything including vegetables. Thermostat seems stuck on coldest.",
        "Temperature reading on {product} display doesn't match actual temperature inside.",
        "{product} not maintaining set temperature. Ice cream melts while veggies freeze.",
        "Thermostat in my {product} seems dead. No response when I adjust temperature settings.",
    ],
    "Heating Element": [
        "My {product} doesn't heat water anymore. Dishes come out cold and greasy.",
        "Heating element in {product} makes a loud popping noise when it activates.",
        "Water not getting hot enough in my {product}. Detergent doesn't dissolve properly.",
        "{product} trips the breaker when the heating cycle starts. Electrical issue suspected.",
        "The heating element seems to have burned out in my {product}. No hot water at all.",
    ],
    "Charging Port": [
        "Charging port on my {product} is loose. Cable falls out unless held at an angle.",
        "My {product} only charges when the cable is bent a certain way. Port seems damaged.",
        "Debris stuck in the charging port of {product}. Cleaned it but still won't charge reliably.",
        "Fast charging connector doesn't fit properly in my {product} anymore.",
        "Sparking from the charging port when I plug in my {product}. Scared to charge it now.",
    ],
    "Wi-Fi Module": [
        "My {product} keeps disconnecting from WiFi every few minutes. Smart features unusable.",
        "Can't connect {product} to home network at all. Tried resetting multiple times.",
        "WiFi range on my {product} is terrible. Only works if router is in the same room.",
        "Smart features on {product} stopped working after firmware update. WiFi connected but app says offline.",
        "My {product} WiFi module seems completely dead. No networks detected at all.",
    ],
    "Fan Motor": [
        "Fan in my {product} makes a clicking noise and barely pushes any air.",
        "The fan motor in {product} stopped working. Unit overheats and shuts down.",
        "Rattling noise from the fan area of my {product}. Sounds like something is loose inside.",
        "My {product} fan runs at full speed all the time, regardless of temperature setting.",
        "Fan blades seem bent inside my {product}. Uneven airflow and vibration.",
    ],
    "Spray Arm": [
        "Spray arm in my {product} is not rotating. Dishes on top rack come out dirty.",
        "My {product} spray arm seems clogged. Water pressure is very weak during wash.",
        "The spray arm fell off inside my {product} during a cycle. Found it loose at the bottom.",
        "Spray arm nozzles are blocked in my {product}. Only half the dishes get cleaned.",
        "My {product} makes a loud thwacking noise — spray arm is hitting the rack.",
    ],
    "generic": [
        "Very disappointed with my {product}. Multiple issues since purchase {age} months ago.",
        "My {product} has been problematic. Third time calling for the same issue.",
        "Requesting full refund for {product}. Quality is terrible for the price paid.",
        "Repeated failures in my {product}. Service center says parts not available. Unacceptable.",
        "My {product} worked fine for {age} months then suddenly multiple things broke at once.",
    ],
}

# ── Anomaly patterns (for ML to detect) ──
ANOMALY_PATTERNS = [
    # Pattern 1: Motor failures spike in South region for WM-X200 in April-May 2025
    {"product": "WM-X200", "component": "Motor", "region": "South", "start": "2025-04-01", "end": "2025-05-15", "multiplier": 5, "severity_bias": "Critical"},
    # Pattern 2: Battery swelling epidemic in PH-P900 across all regions in March 2025
    {"product": "PH-P900", "component": "Battery", "region": None, "start": "2025-03-01", "end": "2025-03-31", "multiplier": 8, "severity_bias": "Critical"},
    # Pattern 3: PCB failures in AC-C700 after firmware update (June 2025)
    {"product": "AC-C700", "component": "PCB", "region": None, "start": "2025-06-01", "end": "2025-06-20", "multiplier": 6, "severity_bias": "Medium"},
    # Pattern 4: Compressor issues in REF-F400 in East region (bad batch)
    {"product": "REF-F400", "component": "Compressor", "region": "East", "start": "2025-02-01", "end": "2025-03-15", "multiplier": 4, "severity_bias": "Critical"},
    # Pattern 5: Display defects in TV-T500 (manufacturing defect, all regions)
    {"product": "TV-T500", "component": "Display Panel", "region": None, "start": "2025-05-01", "end": "2025-05-31", "multiplier": 5, "severity_bias": "Medium"},
]

RESOLUTIONS = {
    "Low": ["Provided troubleshooting steps via phone", "Guided customer through reset procedure", "Issue resolved after firmware update", "Customer education — normal operation", "Scheduled routine maintenance visit"],
    "Medium": ["Part replaced under warranty", "Technician dispatched — issue fixed on-site", "Unit picked up for repair — returned in 5 days", "Replacement part ordered — ETA 3 days", "Temporary workaround provided, permanent fix scheduled"],
    "Critical": ["Emergency replacement unit dispatched", "Full unit replacement under warranty", "Escalated to engineering team — safety concern", "Product recalled — batch identified", "Immediate repair + compensation provided"],
}


def generate_ticket_id(index: int) -> str:
    return f"TKT-{2025}{index:06d}"


def random_date(start_str: str, end_str: str) -> datetime:
    start = datetime.strptime(start_str, "%Y-%m-%d")
    end = datetime.strptime(end_str, "%Y-%m-%d")
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, max(delta, 1)))


def get_complaint_text(component: str, product_name: str, age_months: int) -> str:
    key = component if component in COMPLAINT_TEMPLATES else "generic"
    # Check similar keys
    if key == "generic":
        for k in COMPLAINT_TEMPLATES:
            if k.lower() in component.lower() or component.lower() in k.lower():
                key = k
                break
    templates = COMPLAINT_TEMPLATES.get(key, COMPLAINT_TEMPLATES["generic"])
    template = random.choice(templates)
    days_ago = random.randint(1, 30)
    text = template.format(product=product_name, age=age_months, days=days_ago)

    # Add variation: sometimes customers add extra context
    extras = [
        f" Purchased from {random.choice(['Amazon', 'Flipkart', 'Croma', 'Reliance Digital', 'local dealer'])}.",
        f" This is my {random.choice(['2nd', '3rd', '4th'])} complaint about this issue.",
        f" Model number: {random.choice(list(PRODUCTS.keys()))}.",
        f" I paid ₹{random.randint(5000, 60000)} for this product and expected better quality.",
        " Please resolve this urgently.",
        " I want a full refund if this isn't fixed immediately.",
        " Your service center said they can't help. Very frustrated.",
        " Other users on social media are reporting the same issue.",
        "",  # no extra
        "",
        "",
    ]
    text += random.choice(extras)
    return text


def assign_severity(component: str, text: str, is_anomaly: bool, severity_bias: str = None) -> str:
    if severity_bias and is_anomaly:
        # Anomaly tickets tend toward the biased severity
        return random.choices(SEVERITIES, weights=[0.1, 0.2, 0.7] if severity_bias == "Critical" else [0.2, 0.6, 0.2])[0]

    # Normal severity distribution based on keywords
    text_lower = text.lower()
    if any(w in text_lower for w in ["fire", "smoke", "safety", "burn", "swell", "spark", "danger"]):
        return random.choices(SEVERITIES, weights=[0.05, 0.15, 0.8])[0]
    elif any(w in text_lower for w in ["stopped", "dead", "won't", "broken", "not working", "failed"]):
        return random.choices(SEVERITIES, weights=[0.1, 0.5, 0.4])[0]
    elif any(w in text_lower for w in ["noise", "slow", "intermittent", "flicker"]):
        return random.choices(SEVERITIES, weights=[0.3, 0.5, 0.2])[0]
    else:
        return random.choices(SEVERITIES, weights=[0.4, 0.4, 0.2])[0]


def generate_dataset(n: int = 10000) -> pd.DataFrame:
    records = []
    date_start = "2025-01-01"
    date_end = "2025-07-31"

    # ── Phase 1: Generate normal tickets (80% of data) ──
    normal_count = int(n * 0.80)
    for i in range(normal_count):
        sku = random.choice(list(PRODUCTS.keys()))
        prod = PRODUCTS[sku]
        component = random.choice(prod["components"])
        region = random.choice(REGIONS)
        city = random.choice(REGION_CITIES[region])
        age_months = random.randint(1, 36)
        purchase_date = datetime.strptime(date_start, "%Y-%m-%d") - timedelta(days=age_months * 30)
        complaint_date = random_date(date_start, date_end)
        text = get_complaint_text(component, prod["name"], age_months)
        severity = assign_severity(component, text, False)
        days_to_resolve = {"Low": random.randint(1, 3), "Medium": random.randint(2, 7), "Critical": random.randint(1, 14)}[severity]
        resolution = random.choice(RESOLUTIONS[severity])

        records.append({
            "ticket_id": generate_ticket_id(i),
            "date": complaint_date.strftime("%Y-%m-%d"),
            "product_sku": sku,
            "product_name": prod["name"],
            "product_category": prod["category"],
            "component": component,
            "region": region,
            "city": city,
            "severity": severity,
            "description": text,
            "source": random.choice(SOURCES),
            "customer_id": f"CUST-{random.randint(10000, 99999)}",
            "purchase_date": purchase_date.strftime("%Y-%m-%d"),
            "age_months": age_months,
            "days_to_resolve": days_to_resolve,
            "resolution": resolution,
            "is_repeat": random.choices([True, False], weights=[0.15, 0.85])[0],
            "is_anomaly_pattern": False,
        })

    # ── Phase 2: Generate anomaly-pattern tickets (20% of data) ──
    anomaly_count = n - normal_count
    tickets_per_pattern = anomaly_count // len(ANOMALY_PATTERNS)

    for pattern in ANOMALY_PATTERNS:
        for j in range(tickets_per_pattern):
            idx = normal_count + ANOMALY_PATTERNS.index(pattern) * tickets_per_pattern + j
            sku = pattern["product"]
            prod = PRODUCTS[sku]
            component = pattern["component"]
            region = pattern["region"] if pattern["region"] else random.choice(REGIONS)
            city = random.choice(REGION_CITIES[region])
            age_months = random.randint(1, 24)
            purchase_date = datetime.strptime(pattern["start"], "%Y-%m-%d") - timedelta(days=age_months * 30)
            complaint_date = random_date(pattern["start"], pattern["end"])
            text = get_complaint_text(component, prod["name"], age_months)
            severity = assign_severity(component, text, True, pattern["severity_bias"])
            days_to_resolve = {"Low": random.randint(1, 3), "Medium": random.randint(2, 7), "Critical": random.randint(1, 14)}[severity]
            resolution = random.choice(RESOLUTIONS[severity])

            records.append({
                "ticket_id": generate_ticket_id(idx),
                "date": complaint_date.strftime("%Y-%m-%d"),
                "product_sku": sku,
                "product_name": prod["name"],
                "product_category": prod["category"],
                "component": component,
                "region": region,
                "city": city,
                "severity": severity,
                "description": text,
                "source": random.choice(SOURCES),
                "customer_id": f"CUST-{random.randint(10000, 99999)}",
                "purchase_date": purchase_date.strftime("%Y-%m-%d"),
                "age_months": age_months,
                "days_to_resolve": days_to_resolve,
                "resolution": resolution,
                "is_repeat": random.choices([True, False], weights=[0.25, 0.75])[0],
                "is_anomaly_pattern": True,
            })

    # Fill remaining if any
    while len(records) < n:
        sku = random.choice(list(PRODUCTS.keys()))
        prod = PRODUCTS[sku]
        component = random.choice(prod["components"])
        region = random.choice(REGIONS)
        city = random.choice(REGION_CITIES[region])
        age_months = random.randint(1, 36)
        purchase_date = datetime.strptime(date_start, "%Y-%m-%d") - timedelta(days=age_months * 30)
        complaint_date = random_date(date_start, date_end)
        text = get_complaint_text(component, prod["name"], age_months)
        severity = assign_severity(component, text, False)
        days_to_resolve = {"Low": random.randint(1, 3), "Medium": random.randint(2, 7), "Critical": random.randint(1, 14)}[severity]
        resolution = random.choice(RESOLUTIONS[severity])
        records.append({
            "ticket_id": generate_ticket_id(len(records)),
            "date": complaint_date.strftime("%Y-%m-%d"),
            "product_sku": sku,
            "product_name": prod["name"],
            "product_category": prod["category"],
            "component": component,
            "region": region,
            "city": city,
            "severity": severity,
            "description": text,
            "source": random.choice(SOURCES),
            "customer_id": f"CUST-{random.randint(10000, 99999)}",
            "purchase_date": purchase_date.strftime("%Y-%m-%d"),
            "age_months": age_months,
            "days_to_resolve": days_to_resolve,
            "resolution": resolution,
            "is_repeat": random.choices([True, False], weights=[0.15, 0.85])[0],
            "is_anomaly_pattern": False,
        })

    df = pd.DataFrame(records)
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)  # shuffle
    df["ticket_id"] = [generate_ticket_id(i) for i in range(len(df))]
    return df


if __name__ == "__main__":
    print("Generating 10,000 synthetic tickets...")
    df = generate_dataset(10000)

    os.makedirs("data/raw", exist_ok=True)
    output_path = "data/raw/tickets.csv"
    df.to_csv(output_path, index=False)

    print(f"\n✅ Generated {len(df)} tickets → {output_path}")
    print(f"\n── Dataset Summary ──")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
    print(f"Products: {df['product_name'].nunique()}")
    print(f"Components: {df['component'].nunique()}")
    print(f"Regions: {df['region'].nunique()}")
    print(f"\nSeverity Distribution:")
    print(df['severity'].value_counts().to_string())
    print(f"\nAnomaly pattern tickets: {df['is_anomaly_pattern'].sum()} ({df['is_anomaly_pattern'].mean()*100:.1f}%)")
    print(f"\nTop 5 components by complaints:")
    print(df['component'].value_counts().head().to_string())
    print(f"\nSample ticket:")
    sample = df.iloc[0]
    print(f"  ID: {sample['ticket_id']}")
    print(f"  Product: {sample['product_name']}")
    print(f"  Component: {sample['component']}")
    print(f"  Severity: {sample['severity']}")
    print(f"  Text: {sample['description'][:150]}...")
