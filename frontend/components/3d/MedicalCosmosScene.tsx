"use client";

import { useRef, useMemo } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";

function CoreSphere() {
  const meshRef = useRef<THREE.Mesh>(null);

  useFrame((state) => {
    if (meshRef.current) {
      meshRef.current.rotation.y = state.clock.elapsedTime * 0.2;
      meshRef.current.rotation.x = Math.sin(state.clock.elapsedTime * 0.3) * 0.1;
    }
  });

  return (
    <mesh ref={meshRef}>
      <sphereGeometry args={[2, 64, 64]} />
      <meshStandardMaterial
        color="#4f46e5"
        emissive="#4f46e5"
        emissiveIntensity={2}
        roughness={0.1}
        metalness={0.9}
      />
    </mesh>
  );
}

function OrbitingNode({ radius, color, size, speed, offset }: {
  radius: number;
  color: string;
  size: number;
  speed: number;
  offset: number;
}) {
  const meshRef = useRef<THREE.Mesh>(null);
  const groupRef = useRef<THREE.Group>(null);

  useFrame((state) => {
    if (groupRef.current) {
      const t = state.clock.elapsedTime * speed + offset;
      groupRef.current.position.x = Math.cos(t) * radius;
      groupRef.current.position.z = Math.sin(t) * radius;
      groupRef.current.position.y = Math.sin(t * 1.5) * (radius * 0.3);
    }
    if (meshRef.current) {
      meshRef.current.rotation.y = state.clock.elapsedTime * 2;
    }
  });

  return (
    <group ref={groupRef}>
      <mesh ref={meshRef}>
        <sphereGeometry args={[size, 32, 32]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={1.5}
          roughness={0.2}
          metalness={0.8}
        />
      </mesh>
    </group>
  );
}

function OrbitRing({ radius, color, opacity = 0.2 }: {
  radius: number;
  color: string;
  opacity?: number;
}) {
  return (
    <mesh rotation={[Math.PI / 2, 0, 0]}>
      <torusGeometry args={[radius, 0.02, 16, 100]} />
      <meshBasicMaterial color={color} transparent opacity={opacity} />
    </mesh>
  );
}

function ConnectionLines() {
  const geometry = useMemo(() => {
    const points = [];
    const nodes = [
      [0, 0, 0],
      [3.5, 0, 0],
      [-3, 1, 2],
      [2, -2, 3],
      [-2, 2, -2],
      [1, 3, -1],
      [-1, -3, 1],
    ];
    const connections = [
      [0, 1], [0, 2], [0, 3], [0, 4], [0, 5], [0, 6],
      [1, 5], [2, 6], [3, 5], [4, 6],
    ];
    for (const [a, b] of connections) {
      points.push(
        new THREE.Vector3(...nodes[a]),
        new THREE.Vector3(...nodes[b])
      );
    }
    return new THREE.BufferGeometry().setFromPoints(points);
  }, []);

  return (
    <lineSegments geometry={geometry}>
      <lineBasicMaterial color="#4f46e5" transparent opacity={0.3} />
    </lineSegments>
  );
}

export function MedicalCosmosScene() {
  return (
    <>
      <fog attach="fog" args={["#050510", 15, 40]} />

      <ambientLight intensity={0.5} />
      <directionalLight position={[10, 10, 5]} intensity={1.5} />
      <pointLight position={[0, 0, 8]} intensity={3} color="#4f46e5" distance={20} />
      <pointLight position={[-8, -5, -5]} intensity={2} color="#06b6d4" distance={20} />
      <pointLight position={[5, -5, -5]} intensity={2} color="#ec4899" distance={20} />

      <CoreSphere />

      <OrbitingNode radius={4} color="#06b6d4" size={0.7} speed={0.4} offset={0} />
      <OrbitingNode radius={4} color="#10b981" size={0.8} speed={0.35} offset={2} />
      <OrbitingNode radius={5} color="#f59e0b" size={0.6} speed={0.3} offset={4} />
      <OrbitingNode radius={5} color="#ec4899" size={0.7} speed={0.25} offset={1} />
      <OrbitingNode radius={6} color="#8b5cf6" size={0.5} speed={0.2} offset={3} />
      <OrbitingNode radius={6} color="#ef4444" size={0.6} speed={0.15} offset={5} />

      <OrbitRing radius={4} color="#06b6d4" />
      <OrbitRing radius={5} color="#f59e0b" />
      <OrbitRing radius={6} color="#8b5cf6" />

      <ConnectionLines />
    </>
  );
}
