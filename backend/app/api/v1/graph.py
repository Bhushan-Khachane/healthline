from typing import Any, Dict
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.graph.medical_graph import medical_graph_service

router = APIRouter()


@router.get("/patient/{patient_id}")
async def get_patient_graph(
    patient_id: UUID, format: str = "sigma", db: AsyncSession = Depends(get_db)
):
    """Get knowledge graph for a patient."""
    graph = await medical_graph_service.build_patient_graph(db, patient_id)

    if format == "three" or format == "3d":
        return graph.to_three_format()
    return graph.to_sigma_format()


@router.get("/provider/{provider_id}")
async def get_provider_graph(
    provider_id: UUID, format: str = "sigma", db: AsyncSession = Depends(get_db)
):
    """Get knowledge graph for a provider's entire patient base."""
    graph = await medical_graph_service.build_provider_graph(db, provider_id)

    if format == "three" or format == "3d":
        return graph.to_three_format()
    return graph.to_sigma_format()


@router.get("/demo")
async def get_demo_graph(format: str = "sigma"):
    """Get a demo medical knowledge graph."""
    from app.graph.medical_graph import MedicalGraphNode, MedicalGraphEdge, MedicalKnowledgeGraph

    graph = MedicalKnowledgeGraph()

    # Demo patient
    graph.add_node(
        MedicalGraphNode(
            id="patient-1", label="Rahul Sharma", node_type="patient",
            color="#3b82f6", size=2.0,
            properties={"blood_group": "O+", "age": 45},
        )
    )
    graph.add_node(
        MedicalGraphNode(
            id="condition-1", label="Type 2 Diabetes", node_type="condition",
            color="#ef4444", size=1.2,
        )
    )
    graph.add_node(
        MedicalGraphNode(
            id="condition-2", label="Hypertension", node_type="condition",
            color="#f59e0b", size=1.2,
        )
    )
    graph.add_node(
        MedicalGraphNode(
            id="med-1", label="Metformin 500mg", node_type="medication",
            color="#10b981", size=1.0,
        )
    )
    graph.add_node(
        MedicalGraphNode(
            id="med-2", label="Amlodipine 5mg", node_type="medication",
            color="#10b981", size=1.0,
        )
    )
    graph.add_node(
        MedicalGraphNode(
            id="report-1", label="HbA1c: 7.2%", node_type="report",
            color="#8b5cf6", size=0.9,
        )
    )
    graph.add_node(
        MedicalGraphNode(
            id="doctor-1", label="Dr. Mehta", node_type="provider",
            color="#06b6d4", size=1.5,
        )
    )

    graph.add_edge(MedicalGraphEdge("patient-1", "condition-1", "HAS_CONDITION", "#ef4444", 2.0))
    graph.add_edge(MedicalGraphEdge("patient-1", "condition-2", "HAS_CONDITION", "#f59e0b", 2.0))
    graph.add_edge(MedicalGraphEdge("condition-1", "med-1", "TREATED_BY", "#10b981", 1.5))
    graph.add_edge(MedicalGraphEdge("condition-2", "med-2", "TREATED_BY", "#10b981", 1.5))
    graph.add_edge(MedicalGraphEdge("patient-1", "report-1", "HAS_REPORT", "#8b5cf6", 1.0))
    graph.add_edge(MedicalGraphEdge("patient-1", "doctor-1", "TREATED_BY", "#06b6d4", 1.5))

    if format == "three" or format == "3d":
        return graph.to_three_format()
    return graph.to_sigma_format()
