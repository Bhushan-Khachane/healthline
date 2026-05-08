# HealthLine API Reference

## Authentication

All API endpoints (except webhook and health check) require JWT Bearer token authentication.

```http
Authorization: Bearer <token>
```

### Login
```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "phone": "+919876543210",
  "password": "your_password"
}
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

## Providers

### List Providers
```http
GET /api/v1/providers/
```

### Get Provider
```http
GET /api/v1/providers/{provider_id}
```

### Create Provider
```http
POST /api/v1/providers/
Content-Type: application/json

{
  "name": "City Care Clinic",
  "provider_type": "clinic",
  "phone": "+919876543210",
  "email": "info@citycare.com",
  "address_line1": "123 Main Road",
  "city": "Mumbai",
  "state": "Maharashtra",
  "pincode": "400001",
  "password": "secure_password_123"
}
```

### Update Provider
```http
PUT /api/v1/providers/{provider_id}
Content-Type: application/json

{
  "name": "Updated Clinic Name",
  "whatsapp_phone_number_id": "1234567890"
}
```

## Patients

### List Patients
```http
GET /api/v1/patients/
```

### Get Patient
```http
GET /api/v1/patients/{patient_id}
```

### Create Patient
```http
POST /api/v1/patients/
Content-Type: application/json

{
  "provider_id": "uuid-here",
  "phone": "+919876543211",
  "name": "Rahul Sharma",
  "email": "rahul@example.com",
  "date_of_birth": "1980-01-01",
  "gender": "male",
  "blood_group": "O+",
  "language": "hi",
  "allergies": ["Penicillin"],
  "chronic_conditions": ["Type 2 Diabetes"],
  "emergency_contacts": [
    {"name": "Priya", "phone": "+919876543212", "relation": "wife"}
  ]
}
```

### Update Health Wallet
```http
POST /api/v1/patients/{patient_id}/health-wallet
Content-Type: application/json

{
  "key": "last_bp",
  "value": "130/85"
}
```

## Appointments

### List Appointments
```http
GET /api/v1/appointments/
```

### Get Appointment
```http
GET /api/v1/appointments/{appointment_id}
```

### Update Appointment
```http
PUT /api/v1/appointments/{appointment_id}
Content-Type: application/json

{
  "status": "confirmed",
  "doctor_name": "Dr. Mehta"
}
```

### Cancel Appointment
```http
DELETE /api/v1/appointments/{appointment_id}
```

### Get Available Slots
```http
GET /api/v1/appointments/slots/available?provider_id=uuid&specialty=Cardiology&date=2026-05-10
```

## Pharmacy

### Search Medicines
```http
GET /api/v1/pharmacy/medicines/search?query=paracetamol&provider_id=uuid
```

### Create Order
```http
POST /api/v1/pharmacy/orders
Content-Type: application/json

{
  "patient_id": "uuid-here",
  "pharmacy_id": "uuid-here",
  "medicines": [
    {"medicine_id": "uuid-here", "quantity": 2}
  ]
}
```

### Check Drug Interactions
```http
POST /api/v1/pharmacy/drug-interactions
Content-Type: application/json

["Metformin", "Amlodipine", "Atorvastatin"]
```

## Ambulance

### Dispatch Ambulance
```http
POST /api/v1/ambulance/dispatch
Content-Type: application/json

{
  "patient_id": "uuid-here",
  "latitude": 19.0760,
  "longitude": 72.8777
}
```

### Get Ambulance Location
```http
GET /api/v1/ambulance/{ambulance_id}/location
```

## Lab Reports

### Upload Report
```http
POST /api/v1/reports/upload
Content-Type: multipart/form-data

patient_id: uuid-here
report_type: CBC
file: [binary file data]
```

### Get Report Analysis
```http
GET /api/v1/reports/{report_id}/analysis
```

## Conversations

### List Conversations
```http
GET /api/v1/conversations/?provider_id=uuid&limit=50
```

### Get Conversation
```http
GET /api/v1/conversations/{conversation_id}
```

## Knowledge Graph

### Get Demo Graph
```http
GET /api/v1/graph/demo?format=three
```

### Get Patient Graph
```http
GET /api/v1/graph/patient/{patient_id}?format=three
```

### Get Provider Graph
```http
GET /api/v1/graph/provider/{provider_id}?format=sigma
```

**Format options:** `sigma` (2D), `three` or `3d` (3D layout)

## Webhook

### Verify Webhook (Meta Challenge)
```http
GET /webhook/whatsapp?hub.mode=subscribe&hub.verify_token=healthline_webhook_verify_token&hub.challenge=1234567890
```

### Receive Webhook
```http
POST /webhook/whatsapp
Content-Type: application/json
X-Hub-Signature-256: sha256=...

{
  "object": "whatsapp_business_account",
  "entry": [...]
}
```

## Health Check

```http
GET /health
```

Response:
```json
{
  "status": "healthy",
  "service": "healthline-api",
  "version": "0.1.0"
}
```
