"use client";

import { useRef, useMemo } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";

function StatRing({ position, color, speed, label, value }: {
  position: [number, number, number];
  color: string;
  speed: number;
  label: string;
  value: string;
}) {
  const ringRef = useRef<THREE.Mesh>(null);
  const radius = 1.2;

  useFrame((state) => {
    if (ringRef.current) {
      ringRef.current.rotation.z = state.clock.elapsedTime * speed;
      ringRef.current.rotation.x = Math.sin(state.clock.elapsedTime * 0.5) * 0.2;
    }
  });

  const geometry = useMemo(() => {
    return new THREE.TorusGeometry(radius, 0.02, 16, 100);
  }, []);

  return (
    <group position={position}>
      <mesh ref={ringRef} geometry={geometry}>
        <meshBasicMaterial color={color} transparent opacity={0.6} />
      </mesh>
      {/* Simple floating label using basic geometry instead of Text */}
      <mesh position={[0, 0.2, 0.5]}>
        <planeGeometry args={[2.2, 0.5]} />
        <meshBasicMaterial color="#000000" transparent opacity={0.5} />
      </mesh>
      <mesh position={[0, -0.3, 0.5]}>
        <planeGeometry args={[1.5, 0.3]} />
        <meshBasicMaterial color="#000000" transparent opacity={0.3} />
      </mesh>
    </group>
  );
}

export function FloatingStats() {
  const stats = [
    { position: [-6, 3, -5] as [number, number, number], color: "#10b981", speed: 0.3, label: "Patients", value: "1,247" },
    { position: [6, 3, -5] as [number, number, number], color: "#4f46e5", speed: 0.4, label: "Appointments", value: "89" },
    { position: [-6, -3, -5] as [number, number, number], color: "#f59e0b", speed: 0.35, label: "Reports", value: "342" },
    { position: [6, -3, -5] as [number, number, number], color: "#ec4899", speed: 0.25, label: "Medicines", value: "1,856" },
  ];

  return (
    <group>
      {stats.map((stat, i) => (
        <StatRing key={i} {...stat} />
      ))}
    </group>
  );
}
