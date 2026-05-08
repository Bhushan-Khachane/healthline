"use client";

import { useRef, useMemo } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";

interface GraphNode {
  id: string;
  label: string;
  position: [number, number, number];
  color: string;
  size: number;
  category: string;
}

interface GraphEdge {
  source: string;
  target: string;
  color: string;
}

function GraphNodeMesh({ node, onHover }: { node: GraphNode; onHover?: (node: GraphNode | null) => void }) {
  const meshRef = useRef<THREE.Mesh>(null);

  useFrame((state) => {
    if (meshRef.current) {
      meshRef.current.scale.setScalar(
        node.size * (1 + Math.sin(state.clock.elapsedTime * 2) * 0.1)
      );
    }
  });

  return (
    <group position={node.position}>
      <mesh
        ref={meshRef}
        onPointerOver={() => onHover?.(node)}
        onPointerOut={() => onHover?.(null)}
      >
        <sphereGeometry args={[node.size, 32, 32]} />
        <meshStandardMaterial
          color={node.color}
          emissive={node.color}
          emissiveIntensity={0.8}
          roughness={0.3}
          metalness={0.7}
        />
      </mesh>
    </group>
  );
}

function GraphEdgeLine({ source, target, color }: {
  source: [number, number, number];
  target: [number, number, number];
  color: string;
}) {
  const geometry = useMemo(() => {
    const points = [new THREE.Vector3(...source), new THREE.Vector3(...target)];
    return new THREE.BufferGeometry().setFromPoints(points);
  }, [source, target]);

  return (
    <lineSegments geometry={geometry}>
      <lineBasicMaterial color={color} transparent opacity={0.4} />
    </lineSegments>
  );
}

export function KnowledgeGraph3D() {
  const groupRef = useRef<THREE.Group>(null);

  useFrame((state) => {
    if (groupRef.current) {
      groupRef.current.rotation.y = state.clock.elapsedTime * 0.03;
    }
  });

  const { nodes, edges } = useMemo(() => {
    const nodes: GraphNode[] = [
      { id: "patient-1", label: "Rahul S.", position: [0, 0, 0], color: "#3b82f6", size: 0.5, category: "patient" },
      { id: "condition-1", label: "Diabetes", position: [2, 1, -1], color: "#ef4444", size: 0.3, category: "condition" },
      { id: "condition-2", label: "Hypertension", position: [-2, 1, 1], color: "#f59e0b", size: 0.3, category: "condition" },
      { id: "med-1", label: "Metformin", position: [3, -1, 0], color: "#10b981", size: 0.25, category: "medication" },
      { id: "med-2", label: "Amlodipine", position: [-3, -1, -1], color: "#10b981", size: 0.25, category: "medication" },
      { id: "report-1", label: "HbA1c: 7.2%", position: [1, 2, 1], color: "#8b5cf6", size: 0.2, category: "report" },
      { id: "report-2", label: "BP: 130/85", position: [-1, 2, -1], color: "#8b5cf6", size: 0.2, category: "report" },
      { id: "doctor-1", label: "Dr. Mehta", position: [0, -2, 2], color: "#06b6d4", size: 0.4, category: "provider" },
    ];

    const edges: GraphEdge[] = [
      { source: "patient-1", target: "condition-1", color: "#ef4444" },
      { source: "patient-1", target: "condition-2", color: "#f59e0b" },
      { source: "condition-1", target: "med-1", color: "#10b981" },
      { source: "condition-2", target: "med-2", color: "#10b981" },
      { source: "patient-1", target: "report-1", color: "#8b5cf6" },
      { source: "patient-1", target: "report-2", color: "#8b5cf6" },
      { source: "patient-1", target: "doctor-1", color: "#06b6d4" },
    ];

    return { nodes, edges };
  }, []);

  const nodeMap = useMemo(() => {
    const map = new Map<string, GraphNode>();
    nodes.forEach((n) => map.set(n.id, n));
    return map;
  }, [nodes]);

  return (
    <group ref={groupRef} position={[0, 0, -8]}>
      {nodes.map((node) => (
        <GraphNodeMesh key={node.id} node={node} />
      ))}
      {edges.map((edge, i) => {
        const source = nodeMap.get(edge.source);
        const target = nodeMap.get(edge.target);
        if (!source || !target) return null;
        return (
          <GraphEdgeLine
            key={i}
            source={source.position}
            target={target.position}
            color={edge.color}
          />
        );
      })}
    </group>
  );
}
