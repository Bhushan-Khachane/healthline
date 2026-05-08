"""
GitNexus-inspired Medical Knowledge Graph Engine

Builds a graph representation of patient health data for:
- Visualizing patient-condition-medication-report relationships
- Graph-based search and recommendations
- AI agent context enrichment
"""

from typing import Any, Dict, List, Optional
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.appointment import Appointment
from app.models.lab_report import LabReport
from app.models.medicine import Medicine
from app.models.patient import Patient
from app.models.prescription import Prescription
from app.models.provider import Provider

logger = structlog.get_logger()


class MedicalGraphNode:
    """A node in the medical knowledge graph."""

    def __init__(
        self,
        id: str,
        label: str,
        node_type: str,
        properties: Dict[str, Any] = None,
        color: str = "#3b82f6",
        size: float = 1.0,
    ):
        self.id = id
        self.label = label
        self.type = node_type
        self.properties = properties or {}
        self.color = color
        self.size = size


class MedicalGraphEdge:
    """An edge connecting two nodes in the medical graph."""

    def __init__(
        self,
        source: str,
        target: str,
        relation: str,
        properties: Dict[str, Any] = None,
        color: str = "#94a3b8",
        weight: float = 1.0,
    ):
        self.source = source
        self.target = target
        self.relation = relation
        self.properties = properties or {}
        self.color = color
        self.weight = weight


class MedicalKnowledgeGraph:
    """
    Builds and queries a knowledge graph of medical entities.
    Inspired by GitNexus graph architecture.
    """

    NODE_COLORS = {
        "patient": "#3b82f6",
        "provider": "#06b6d4",
        "condition": "#ef4444",
        "medication": "#10b981",
        "report": "#8b5cf6",
        "appointment": "#f59e0b",
        "prescription": "#ec4899",
        "symptom": "#f97316",
        "allergy": "#dc2626",
    }

    def __init__(self):
        self.nodes: Dict[str, MedicalGraphNode] = {}
        self.edges: List[MedicalGraphEdge] = []

    def add_node(self, node: MedicalGraphNode) -> None:
        self.nodes[node.id] = node

    def add_edge(self, edge: MedicalGraphEdge) -> None:
        self.edges.append(edge)

    def to_sigma_format(self) -> Dict[str, Any]:
        """Export graph to Sigma.js compatible format."""
        return {
            "nodes": [
                {
                    "id": n.id,
                    "label": n.label,
                    "type": n.type,
                    "color": n.color,
                    "size": n.size,
                    "x": n.properties.get("x", 0),
                    "y": n.properties.get("y", 0),
                    **n.properties,
                }
                for n in self.nodes.values()
            ],
            "edges": [
                {
                    "id": f"{e.source}-{e.target}",
                    "source": e.source,
                    "target": e.target,
                    "label": e.relation,
                    "color": e.color,
                    "size": e.weight,
                    **e.properties,
                }
                for e in self.edges
            ],
        }

    def to_three_format(self) -> Dict[str, Any]:
        """Export graph to Three.js / React Three Fiber format."""
        node_list = list(self.nodes.values())
        node_positions = {}

        # Simple spherical layout
        import math
        for i, node in enumerate(node_list):
            phi = math.acos(-1 + (2 * i) / len(node_list))
            theta = math.sqrt(len(node_list) * math.pi) * phi
            r = 5 + node.size * 2
            x = r * math.cos(theta) * math.sin(phi)
            y = r * math.sin(theta) * math.sin(phi)
            z = r * math.cos(phi)
            node_positions[node.id] = [x, y, z]

        return {
            "nodes": [
                {
                    "id": n.id,
                    "label": n.label,
                    "type": n.type,
                    "color": n.color,
                    "size": n.size,
                    "position": node_positions[n.id],
                    "properties": n.properties,
                }
                for n in node_list
            ],
            "edges": [
                {
                    "source": e.source,
                    "target": e.target,
                    "relation": e.relation,
                    "color": e.color,
                    "weight": e.weight,
                }
                for e in self.edges
            ],
        }


class MedicalGraphService:
    """Service for building medical knowledge graphs from database."""

    async def build_patient_graph(
        self, db: AsyncSession, patient_id: UUID
    ) -> MedicalKnowledgeGraph:
        """Build a complete knowledge graph for a single patient."""
        graph = MedicalKnowledgeGraph()

        # Fetch patient
        result = await db.execute(
            select(Patient).where(Patient.id == patient_id, Patient.is_deleted == False)
        )
        patient = result.scalar_one_or_none()
        if not patient:
            return graph

        # Add patient node
        patient_node = MedicalGraphNode(
            id=f"patient-{patient.id}",
            label=patient.name or "Unknown",
            node_type="patient",
            color=MedicalKnowledgeGraph.NODE_COLORS["patient"],
            size=2.0,
            properties={
                "phone": patient.phone,
                "blood_group": patient.blood_group.value if patient.blood_group else None,
                "age": self._calculate_age(patient.date_of_birth),
            },
        )
        graph.add_node(patient_node)

        # Add condition nodes
        for condition in patient.chronic_conditions or []:
            node = MedicalGraphNode(
                id=f"condition-{condition}",
                label=condition,
                node_type="condition",
                color=MedicalKnowledgeGraph.NODE_COLORS["condition"],
                size=1.2,
            )
            graph.add_node(node)
            graph.add_edge(
                MedicalGraphEdge(
                    source=patient_node.id,
                    target=node.id,
                    relation="HAS_CONDITION",
                    color="#ef4444",
                    weight=2.0,
                )
            )

        # Add allergy nodes
        for allergy in patient.allergies or []:
            node = MedicalGraphNode(
                id=f"allergy-{allergy}",
                label=allergy,
                node_type="allergy",
                color=MedicalKnowledgeGraph.NODE_COLORS["allergy"],
                size=0.8,
            )
            graph.add_node(node)
            graph.add_edge(
                MedicalGraphEdge(
                    source=patient_node.id,
                    target=node.id,
                    relation="HAS_ALLERGY",
                    color="#dc2626",
                    weight=1.5,
                )
            )

        # Add medication nodes
        for med in patient.current_medications or []:
            med_name = med if isinstance(med, str) else med.get("name", "Unknown")
            node = MedicalGraphNode(
                id=f"med-{med_name}",
                label=med_name,
                node_type="medication",
                color=MedicalKnowledgeGraph.NODE_COLORS["medication"],
                size=1.0,
                properties={"dosage": med.get("dosage") if isinstance(med, dict) else None},
            )
            graph.add_node(node)
            graph.add_edge(
                MedicalGraphEdge(
                    source=patient_node.id,
                    target=node.id,
                    relation="TAKES_MEDICATION",
                    color="#10b981",
                    weight=1.5,
                )
            )

        # Fetch lab reports
        reports_result = await db.execute(
            select(LabReport).where(
                LabReport.patient_id == patient_id, LabReport.is_deleted == False
            )
        )
        reports = reports_result.scalars().all()
        for report in reports:
            node = MedicalGraphNode(
                id=f"report-{report.id}",
                label=report.report_type or "Lab Report",
                node_type="report",
                color=MedicalKnowledgeGraph.NODE_COLORS["report"],
                size=0.9,
                properties={
                    "date": report.report_date.isoformat() if report.report_date else None,
                    "ai_analysis": bool(report.ai_analysis),
                },
            )
            graph.add_node(node)
            graph.add_edge(
                MedicalGraphEdge(
                    source=patient_node.id,
                    target=node.id,
                    relation="HAS_REPORT",
                    color="#8b5cf6",
                    weight=1.0,
                )
            )

        # Fetch appointments
        appointments_result = await db.execute(
            select(Appointment).where(
                Appointment.patient_id == patient_id, Appointment.is_deleted == False
            )
        )
        appointments = appointments_result.scalars().all()
        for appt in appointments:
            node = MedicalGraphNode(
                id=f"appointment-{appt.id}",
                label=f"{appt.specialty or 'General'} Appt",
                node_type="appointment",
                color=MedicalKnowledgeGraph.NODE_COLORS["appointment"],
                size=0.8,
                properties={"status": appt.status.value if appt.status else None},
            )
            graph.add_node(node)
            graph.add_edge(
                MedicalGraphEdge(
                    source=patient_node.id,
                    target=node.id,
                    relation="HAS_APPOINTMENT",
                    color="#f59e0b",
                    weight=1.0,
                )
            )

        logger.info("patient_graph_built", patient_id=str(patient_id), nodes=len(graph.nodes), edges=len(graph.edges))
        return graph

    async def build_provider_graph(
        self, db: AsyncSession, provider_id: UUID
    ) -> MedicalKnowledgeGraph:
        """Build a knowledge graph for a provider's entire patient base."""
        graph = MedicalKnowledgeGraph()

        # Fetch provider
        result = await db.execute(
            select(Provider).where(Provider.id == provider_id, Provider.is_deleted == False)
        )
        provider = result.scalar_one_or_none()
        if not provider:
            return graph

        provider_node = MedicalGraphNode(
            id=f"provider-{provider.id}",
            label=provider.name,
            node_type="provider",
            color=MedicalKnowledgeGraph.NODE_COLORS["provider"],
            size=2.5,
            properties={"specialty": provider.provider_type.value if provider.provider_type else None},
        )
        graph.add_node(provider_node)

        # Fetch patients
        patients_result = await db.execute(
            select(Patient).where(
                Patient.provider_id == provider_id, Patient.is_deleted == False
            )
        )
        patients = patients_result.scalars().all()

        for patient in patients:
            patient_graph = await self.build_patient_graph(db, patient.id)
            for node in patient_graph.nodes.values():
                if node.id not in graph.nodes:
                    graph.add_node(node)
            for edge in patient_graph.edges:
                graph.add_edge(edge)

            # Link patient to provider
            graph.add_edge(
                MedicalGraphEdge(
                    source=provider_node.id,
                    target=f"patient-{patient.id}",
                    relation="TREATS",
                    color="#06b6d4",
                    weight=1.0,
                )
            )

        logger.info(
            "provider_graph_built",
            provider_id=str(provider_id),
            nodes=len(graph.nodes),
            edges=len(graph.edges),
        )
        return graph

    def _calculate_age(self, date_of_birth) -> Optional[int]:
        if not date_of_birth:
            return None
        from datetime import date
        today = date.today()
        return today.year - date_of_birth.year - ((today.month, today.day) < (date_of_birth.month, date_of_birth.day))


medical_graph_service = MedicalGraphService()
