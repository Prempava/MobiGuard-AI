# MobiGuard AI

An AI-powered intelligent mobility platform designed to make journeys safer, smarter, and more convenient. MobiGuard AI combines intelligent navigation, computer vision, road intelligence, and Hindsight Memory to assist people across different modes of transportation.

## Overview

Traveling in unfamiliar places can be challenging. People may not know which transportation option to choose, which roads are safe, or where to find essential services. Existing navigation systems mainly focus on directions and traffic information.

MobiGuard AI aims to go beyond traditional navigation by understanding journeys, identifying road conditions, remembering previous incidents, and providing intelligent travel assistance.

The platform is designed for pedestrians, cyclists, motorcyclists, cars, taxis, autos, buses, trucks, and public transportation users.

## Key Features

### 1. AI-Powered Travel Assistant

- Understands user travel requests through natural language.
- Provides personalized travel suggestions.
- Supports different transportation modes.
- Helps users explore unfamiliar locations.
- Designed for multilingual interaction.

### 2. Intelligent Navigation

- Provides route suggestions based on the selected transport mode.
- Compares alternative routes.
- Considers distance, estimated travel time, and reported hazards.
- Helps users adapt to diversions and road closures.
- Supports multimodal journey planning.

### 3. Computer Vision-Based Road Detection

- Uses dashcams in cars and compatible mobile cameras on bikes.
- Identifies potholes, damaged roads, debris, and roadblocks.
- Detects construction areas and potential road hazards.
- Uses video analysis to identify possible accident situations.
- Designed to support compatible camera systems used by different road users.

### 4. Accident Detection and Emergency Assistance

- Identifies potential accident situations using available visual and contextual information.
- Records incident location and relevant details.
- Provides emergency alerts when authorized.
- Supports emergency contact notifications.
- Helps users locate nearby hospitals and emergency services.

### 5. Hindsight Memory

- Remembers historical road incidents and hazards.
- Tracks reported road conditions and repair updates.
- Identifies recurring problem areas.
- Learns user-approved travel preferences.
- Uses past information to improve future travel recommendations.

### 6. Community-Based Road Intelligence

- Allows users to report road hazards and incidents.
- Supports reports about potholes, waterlogging, roadblocks, and construction.
- Maintains incident verification statuses.
- Helps other users receive relevant road updates.

### 7. Nearby Essential Services

- Finds petrol stations, EV charging stations, and vehicle repair shops.
- Locates hospitals, pharmacies, and emergency services.
- Helps users discover hotels, restaurants, and parking areas.
- Identifies nearby public transportation facilities.

### 8. Smart City and Road Monitoring

- Provides an overview of reported road incidents.
- Helps authorities monitor recurring road problems.
- Supports infrastructure maintenance tracking.
- Provides insights into road safety patterns.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend | FastAPI |
| Frontend | HTML, CSS, JavaScript |
| AI Models | Ollama, Qwen |
| Computer Vision | OpenCV, YOLO |
| Memory System | Hindsight |
| Database | SQLite |
| Maps and Routing | OpenStreetMap, OSRM |
| Testing | Pytest |

## System Architecture

```mermaid
flowchart TD
    A[User / Camera Input] --> B[MobiGuard AI]
    B --> C[AI Travel Assistant]
    B --> D[Navigation Engine]
    B --> E[Computer Vision]
    B --> F[Hindsight Memory]
    C --> G[Travel Recommendations]
    D --> H[Route Suggestions]
    E --> I[Road Incident Detection]
    F --> J[Historical Road Intelligence]
    G --> K[User Interface]
    H --> K
    I --> K
    J --> K
```

## Project Structure

```text
MobiGuard-AI/
|
|-- apps/
|   |-- web/
|
|-- services/
|   |-- api/
|   |-- memory/
|
|-- tests/
|
|-- docs/
|
|-- ai.py
|-- detect.py
|-- features.py
|-- server.py
|-- requirements.txt
|-- docker-compose.yml
|-- .env.example
|-- README.md
```

## Installation

1. Clone the repository.

```bash
git clone https://github.com/Prempava/MobiGuard-AI.git
cd MobiGuard-AI
```

2. Create a virtual environment.

```bash
python -m venv venv
```

3. Activate the environment.

```bash
venv\Scripts\activate
```

4. Install dependencies.

```bash
pip install -r requirements.txt
```

5. Configure the environment variables using `.env.example`.

6. Start the application using the project's configured startup command.

## Development Status

MobiGuard AI is being developed as a prototype. Navigation, backend services, AI integration, and other components are being developed and tested incrementally.

Some advanced capabilities, including live accident detection, emergency-service integrations, and complete Hindsight-based memory workflows, require further implementation and validation.

## Future Scope

- Expand support for transportation modes and regions worldwide.
- Improve real-time road hazard detection.
- Strengthen historical road intelligence.
- Develop more advanced accident detection.
- Integrate additional transport and emergency-service data sources.
- Improve privacy, reliability, and accessibility.

## Contribution

Contributions and suggestions are welcome. The project aims to explore how AI can improve mobility, road safety, and everyday travel experiences.
