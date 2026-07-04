# Entities — gazetteers & synonym map

The extractor (`src/qubot/extract.py`) resolves entities against these lists only. The
right-hand side of every synonym is the **canonical value as it appears in the frozen
`complaints`/`recalls` tables** — this is the closed loop with `context/schemas/*.md`.

## makes (canonical)

Chevrolet, Ford, Honda, Hyundai, Jeep, Kia, Tesla, Toyota

## make synonyms

- chevy => Chevrolet
- chev => Chevrolet
- vw => Volkswagen   (out-of-catalog; resolves to a `missing` entity, not a filter)

## models (canonical)

Bolt EV, Civic, Explorer, Model 3, Optima, RAV4, Sonata, Tucson, Wrangler

## model synonyms

- bolt => Bolt EV
- bolt ev => Bolt EV
- model3 => Model 3
- model 3 => Model 3
- rav 4 => RAV4
- rav-4 => RAV4

## components (canonical — NHTSA taxonomy)

STEERING, ENGINE, ELECTRICAL SYSTEM, POWER TRAIN, STRUCTURE,
FORWARD COLLISION AVOIDANCE, SERVICE BRAKES, VEHICLE SPEED CONTROL,
FUEL/PROPULSION SYSTEM, AIR BAGS, SUSPENSION, VISIBILITY/WIPER,
EXTERIOR LIGHTING, FUEL SYSTEM, LATCHES/LOCKS/LINKAGES, SEAT BELTS,
SEATS, BACK OVER PREVENTION, LANE DEPARTURE, WHEELS, TIRES

## component synonyms

- brakes => SERVICE BRAKES
- brake => SERVICE BRAKES
- braking => SERVICE BRAKES
- airbag => AIR BAGS
- airbags => AIR BAGS
- air bag => AIR BAGS
- steering => STEERING
- steering wheel => STEERING
- engine => ENGINE
- motor => ENGINE
- electrical => ELECTRICAL SYSTEM
- electronics => ELECTRICAL SYSTEM
- battery => ELECTRICAL SYSTEM
- powertrain => POWER TRAIN
- transmission => POWER TRAIN
- drivetrain => POWER TRAIN
- fuel => FUEL SYSTEM
- fuel pump => FUEL SYSTEM
- suspension => SUSPENSION
- wipers => VISIBILITY/WIPER
- wiper => VISIBILITY/WIPER
- headlights => EXTERIOR LIGHTING
- lights => EXTERIOR LIGHTING
- seat belt => SEAT BELTS
- seatbelt => SEAT BELTS
- tires => TIRES
- tire => TIRES
- wheels => WHEELS
- cruise control => VEHICLE SPEED CONTROL
- lane departure => LANE DEPARTURE
- collision avoidance => FORWARD COLLISION AVOIDANCE
- automatic braking => FORWARD COLLISION AVOIDANCE
