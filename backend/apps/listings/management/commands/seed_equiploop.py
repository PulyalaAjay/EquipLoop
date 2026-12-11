from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.bookings.models import Booking, CreditTransaction, Review
from apps.listings.models import Category, Listing

User = get_user_model()


class Command(BaseCommand):
    help = "Seeds EquipLoop with curated neighbor accounts, categories, tools, skills, and sample exchanges."

    @transaction.atomic
    def handle(self, *args, **options):
        if Listing.objects.exists():
            self.stdout.write(self.style.WARNING("EquipLoop data already seeded. Skipping."))
            return

        # 1. Categories
        categories_data = [
            ("Precision Power Tools", "precision-power-tools", "tool", "drill", "Cordless drivers, routers, and workshop precision instruments"),
            ("Electronics & Prototyping", "electronics-prototyping", "tool", "cpu", "Oscilloscopes, soldering stations, and diagnostic rigs"),
            ("Photography & Cinema", "photography-cinema", "tool", "camera", "Prime lenses, gimbals, studio lighting, and field audio"),
            ("Woodcraft & Fabrication", "woodcraft-fabrication", "tool", "hammer", "Joinery clamps, planers, and fine finishing equipment"),
            ("Engineering & Code Mentorship", "engineering-code", "skill", "code-2", "Architecture reviews, Python/React pairing, and debugging"),
            ("Industrial Design & CAD", "industrial-design-cad", "skill", "compass", "Fusion 360, enclosure prototyping, and 3D print prep"),
            ("Home & Mobility Repair", "home-mobility-repair", "skill", "wrench", "Bicycle tune-ups, electrical diagnostics, and appliance care"),
            ("Studio Craft & Audio", "studio-craft-audio", "skill", "mic", "Lighting setups, color grading, and acoustic calibration"),
        ]
        categories = {}
        for name, slug, kind, icon, desc in categories_data:
            cat, _ = Category.objects.get_or_create(
                slug=slug,
                defaults={"name": name, "kind": kind, "icon": icon, "description": desc},
            )
            categories[slug] = cat

        # 2. Neighbor Accounts
        demo_user, _ = User.objects.get_or_create(
            email="demo@equiploop.io",
            defaults={
                "username": "demo_member",
                "full_name": "Arjun Mehta",
                "neighborhood": "Indiranagar",
                "city": "Bengaluru",
                "bio": "Product builder & weekend maker sharing workshop instruments and full-stack mentorship.",
                "credit_balance": 18,
                "trust_score": 4.95,
                "completed_exchanges": 7,
                "verified_neighbor": True,
            },
        )
        demo_user.set_password("EquipLoop@2026")
        demo_user.save()

        elena, _ = User.objects.get_or_create(
            email="elena@equiploop.io",
            defaults={
                "username": "elena_rostova",
                "full_name": "Elena Vance",
                "neighborhood": "Indiranagar",
                "city": "Bengaluru",
                "bio": "Industrial designer specializing in precision joinery, CNC enclosures, and matte finishes.",
                "credit_balance": 24,
                "trust_score": 5.00,
                "completed_exchanges": 14,
                "verified_neighbor": True,
            },
        )
        elena.set_password("EquipLoop@2026")
        elena.save()

        kabir, _ = User.objects.get_or_create(
            email="kabir@equiploop.io",
            defaults={
                "username": "kabir_sen",
                "full_name": "Kabir Sen",
                "neighborhood": "Koramangala",
                "city": "Bengaluru",
                "bio": "Embedded hardware engineer & cyclist. Happy to lend lab scopes or tune drivetrains.",
                "credit_balance": 21,
                "trust_score": 4.90,
                "completed_exchanges": 11,
                "verified_neighbor": True,
            },
        )
        kabir.set_password("EquipLoop@2026")
        kabir.save()

        maya, _ = User.objects.get_or_create(
            email="maya@equiploop.io",
            defaults={
                "username": "maya_lin",
                "full_name": "Maya Kapoor",
                "neighborhood": "HSR Layout",
                "city": "Bengaluru",
                "bio": "Commercial cinematographer lending cinema optics and teaching studio lighting.",
                "credit_balance": 19,
                "trust_score": 4.98,
                "completed_exchanges": 9,
                "verified_neighbor": True,
            },
        )
        maya.set_password("EquipLoop@2026")
        maya.save()

        # Welcome grants
        for u in (demo_user, elena, kabir, maya):
            CreditTransaction.objects.create(
                user=u,
                amount=10,
                tx_type=CreditTransaction.TxType.WELCOME_GRANT,
                description="Founding member Time-Bank grant",
                balance_after=u.credit_balance,
            )

        # 3. Curated Luxury Listings
        listings_seed = [
            {
                "owner": elena,
                "category": categories["precision-power-tools"],
                "kind": "tool",
                "title": "Festool Cordless Track Saw & Guide Rail",
                "subtitle": "Zero-splinter cabinet & hardwood cuts with 1400mm rail",
                "description": "Studio-maintained plunge-cut track saw paired with an anodized 1400mm guide rail and HEPA dust port. Ideal for architectural shelving, oak tabletops, and clean miters.",
                "condition": "mint",
                "credits_per_unit": 3,
                "unit_label": "day",
                "deposit_credits": 4,
                "neighborhood": "Indiranagar",
                "image_url": "https://images.unsplash.com/photo-1504148455328-c376907d081c?auto=format&fit=crop&w=1000&q=80",
                "safety_notes": "Wear eye and hearing protection. Clamp the guide rail before plunging.",
                "specifications": {"Blade": "160mm Fine-Tooth", "Max Cut": "55mm", "Power": "36V Brushless"},
                "featured": True,
                "times_shared": 8,
            },
            {
                "owner": kabir,
                "category": categories["electronics-prototyping"],
                "kind": "tool",
                "title": "Rigol 4-Channel 100MHz Digital Oscilloscope",
                "subtitle": "Benchtop signal analyzer with two calibrated 10x probes",
                "description": "Precision 4-channel digital storage oscilloscope for debugging I2C/SPI buses, PWM motor drivers, and audio circuits. Includes carrying case and logic test leads.",
                "condition": "mint",
                "credits_per_unit": 3,
                "unit_label": "day",
                "deposit_credits": 5,
                "neighborhood": "Koramangala",
                "image_url": "https://images.unsplash.com/photo-1581092160607-ee22621dd758?auto=format&fit=crop&w=1000&q=80",
                "safety_notes": "Do not probe mains AC directly without an isolated differential probe.",
                "specifications": {"Bandwidth": "100 MHz", "Channels": "4 Analog", "Sample Rate": "1 GSa/s"},
                "featured": True,
                "times_shared": 6,
            },
            {
                "owner": maya,
                "category": categories["photography-cinema"],
                "kind": "tool",
                "title": "Sony FE 35mm f/1.4 GM Prime Lens + Matte Filter",
                "subtitle": "Cinema-sharp full-frame prime with Black Pro-Mist 1/4",
                "description": "Flagship G Master 35mm f/1.4 prime lens kept in a climate-controlled dry cabinet. Delivers silky bokeh and crisp micro-contrast for product shoots and portraits.",
                "condition": "mint",
                "credits_per_unit": 4,
                "unit_label": "day",
                "deposit_credits": 5,
                "neighborhood": "HSR Layout",
                "image_url": "https://images.unsplash.com/photo-1516035069371-29a1b244cc32?auto=format&fit=crop&w=1000&q=80",
                "safety_notes": "Keep the front UV/Mist filter attached during outdoor shoots.",
                "specifications": {"Mount": "Sony E-Mount", "Aperture": "f/1.4 - f/16", "Filter Thread": "67mm"},
                "featured": True,
                "times_shared": 5,
            },
            {
                "owner": elena,
                "category": categories["industrial-design-cad"],
                "kind": "skill",
                "title": "1-on-1 Fusion 360 & 3D Enclosure Architecture",
                "subtitle": "Turn rough sketches into tolerance-tested printable CAD assemblies",
                "description": "We will model your hardware enclosure or mechanical bracket live, set snap-fit tolerances for FDM/SLA printing, and export clean STEP & STL files.",
                "condition": "na",
                "credits_per_unit": 2,
                "unit_label": "hour",
                "deposit_credits": 0,
                "neighborhood": "Indiranagar",
                "image_url": "https://images.unsplash.com/photo-1581092580497-e0d23cbdf1dc?auto=format&fit=crop&w=1000&q=80",
                "safety_notes": "Bring rough caliper measurements or reference components.",
                "specifications": {"Software": "Fusion 360", "Format": "In-person or Studio", "Output": "STEP + STL"},
                "featured": True,
                "times_shared": 11,
            },
            {
                "owner": kabir,
                "category": categories["electronics-prototyping"],
                "kind": "tool",
                "title": "Hakko FX-888D Precision Soldering & Hot-Air Kit",
                "subtitle": "Temperature-controlled station with brass cleaner & lead-free solder",
                "description": "Fast-recovery soldering station ideal for SMD rework, custom mechanical keyboards, and sensor modules. Includes flux pen, desoldering braid, and ESD mat.",
                "condition": "excellent",
                "credits_per_unit": 2,
                "unit_label": "day",
                "deposit_credits": 2,
                "neighborhood": "Koramangala",
                "image_url": "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1000&q=80",
                "safety_notes": "Use in a ventilated space and rest the iron exclusively in the ceramic stand.",
                "specifications": {"Temp Range": "200°C - 480°C", "Tips": "Chisel + Fine Conical", "ESD Safe": "Yes"},
                "featured": False,
                "times_shared": 9,
            },
            {
                "owner": demo_user,
                "category": categories["engineering-code"],
                "kind": "skill",
                "title": "Django REST + React Architecture & Code Audit",
                "subtitle": "Deep-dive API design, database indexing, and frontend state review",
                "description": "Focused 1-hour technical pairing session covering DRF serializer optimization, JWT auth flows, React component architecture, and deployment readiness.",
                "condition": "na",
                "credits_per_unit": 2,
                "unit_label": "hour",
                "deposit_credits": 0,
                "neighborhood": "Indiranagar",
                "image_url": "https://images.unsplash.com/photo-1555066931-4365d14bab8c?auto=format&fit=crop&w=1000&q=80",
                "safety_notes": "Share your repository link or schema diagram ahead of the session.",
                "specifications": {"Stack": "Django / DRF / React", "Duration": "60 min", "Format": "Coffee shop or Remote"},
                "featured": False,
                "times_shared": 7,
            },
            {
                "owner": maya,
                "category": categories["studio-craft-audio"],
                "kind": "skill",
                "title": "Executive Lighting & Key-Light Framing Session",
                "subtitle": "Master 3-point lighting for founders, demos, and product reels",
                "description": "Learn how to sculpt dramatic, studio-grade lighting with compact bi-color LEDs, negative fill, and clean audio placement in any apartment or office.",
                "condition": "na",
                "credits_per_unit": 2,
                "unit_label": "hour",
                "deposit_credits": 0,
                "neighborhood": "HSR Layout",
                "image_url": "https://images.unsplash.com/photo-1574717024653-61fd2cf4d44d?auto=format&fit=crop&w=1000&q=80",
                "safety_notes": "Bring your primary camera or phone rig.",
                "specifications": {"Focus": "Key/Fill Ratios", "Audio": "Lav & Boom", "Level": "All levels"},
                "featured": False,
                "times_shared": 4,
            },
            {
                "owner": elena,
                "category": categories["woodcraft-fabrication"],
                "kind": "tool",
                "title": "Bessey Parallel Clamp Quartet + Japanese Pull Saw",
                "subtitle": "Precision panel glue-up clamps (4x 600mm) & Ryoba kerf saw",
                "description": "Dead-flat parallel jaw clamps that prevent bowing during furniture glue-ups, bundled with a razor-sharp Japanese Ryoba pull saw for clean joinery.",
                "condition": "excellent",
                "credits_per_unit": 2,
                "unit_label": "day",
                "deposit_credits": 2,
                "neighborhood": "Indiranagar",
                "image_url": "https://images.unsplash.com/photo-1530124566582-a618bc2615dc?auto=format&fit=crop&w=1000&q=80",
                "safety_notes": "Wipe excess wood glue from the steel bars before it cures.",
                "specifications": {"Clamp Jaw": "600mm Parallel", "Quantity": "4 Clamps + Saw", "Force": "7000 N"},
                "featured": False,
                "times_shared": 10,
            },
            {
                "owner": kabir,
                "category": categories["home-mobility-repair"],
                "kind": "skill",
                "title": "Precision Road & Gravel Bike Tune-Up Clinic",
                "subtitle": "Derailleur indexing, hydraulic brake bleed check & spoke tension",
                "description": "Bring your bicycle over for a hands-on workshop session. We will true minor wheel wobble, index shifting crisply, and teach trailside repair fundamentals.",
                "condition": "na",
                "credits_per_unit": 2,
                "unit_label": "hour",
                "deposit_credits": 0,
                "neighborhood": "Koramangala",
                "image_url": "https://images.unsplash.com/photo-1532298229144-0ec0c57515c7?auto=format&fit=crop&w=1000&q=80",
                "safety_notes": "Park Tool stand and torque wrenches provided.",
                "specifications": {"Tools": "Park Tool Pro Stand", "Drivetrain": "Shimano / SRAM", "Duration": "60-90 min"},
                "featured": False,
                "times_shared": 6,
            },
            {
                "owner": demo_user,
                "category": categories["precision-power-tools"],
                "kind": "tool",
                "title": "Bosch 18V Brushless Hammer Drill & Forstner Bit Set",
                "subtitle": "High-torque brushless driver with masonry & precision wood bits",
                "description": "Compact 18V brushless drill/driver with two 5.0Ah batteries, rapid charger, and titanium-coated bit case for concrete anchors or fine cabinetry.",
                "condition": "mint",
                "credits_per_unit": 2,
                "unit_label": "day",
                "deposit_credits": 3,
                "neighborhood": "Indiranagar",
                "image_url": "https://images.unsplash.com/photo-1572981779307-38b8cabb2407?auto=format&fit=crop&w=1000&q=80",
                "safety_notes": "Verify concealed electrical wiring before drilling into masonry walls.",
                "specifications": {"Torque": "60 Nm", "Batteries": "2x 5.0Ah Li-Ion", "Chuck": "13mm Metal"},
                "featured": False,
                "times_shared": 5,
            },
        ]

        created_listings = []
        for item in listings_seed:
            created_listings.append(Listing.objects.create(**item))

        # 4. Sample Completed & Active Bookings for Demo User
        today = date.today()
        completed_booking = Booking.objects.create(
            listing=created_listings[0],
            borrower=demo_user,
            start_date=today - timedelta(days=9),
            end_date=today - timedelta(days=8),
            units=2,
            total_credits=6,
            deposit_held=4,
            status=Booking.Status.COMPLETED,
            handoff_code="EQ74X9",
            borrower_note="Building a walnut floating desk shelf over the weekend.",
            owner_note="Blade freshly cleaned—enjoy the build!",
            condition_on_checkout="Mint, rail rubber spotless",
            condition_on_return="Returned spotless with dust bag emptied",
        )
        Review.objects.create(
            booking=completed_booking,
            reviewer=demo_user,
            reviewee=elena,
            rating=5,
            comment="Surgical cut quality. Elena walked me through clamping in 5 minutes.",
        )
        CreditTransaction.objects.create(
            user=elena,
            booking=completed_booking,
            amount=6,
            tx_type=CreditTransaction.TxType.LENDING_EARNED,
            description=f"Earned for sharing {created_listings[0].title}",
            balance_after=elena.credit_balance,
        )

        # Active approved booking so Demo user can test Handoff Code Checkout right away
        Booking.objects.create(
            listing=created_listings[1],
            borrower=demo_user,
            start_date=today + timedelta(days=1),
            end_date=today + timedelta(days=2),
            units=2,
            total_credits=6,
            deposit_held=5,
            status=Booking.Status.APPROVED,
            handoff_code="LOOP88",
            borrower_note="Debugging an ESP32 motor controller SPI bus.",
            owner_note="Probes calibrated. Use handoff code LOOP88 at pickup.",
        )

        # Incoming request on Demo User's Bosch Drill so Demo user can test Approve/Decline
        Booking.objects.create(
            listing=created_listings[9],
            borrower=kabir,
            start_date=today + timedelta(days=3),
            end_date=today + timedelta(days=4),
            units=2,
            total_credits=4,
            deposit_held=3,
            status=Booking.Status.REQUESTED,
            borrower_note="Mounting a wall-mounted bike rack in my hallway.",
        )

        self.stdout.write(self.style.SUCCESS("Seeded EquipLoop with 4 neighbors, 8 categories, 10 listings, and sample exchanges."))
