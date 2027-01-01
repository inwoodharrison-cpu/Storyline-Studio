# World art and tech checklist

Apply all of it to every build without being asked. Theme: futuristic universe, film reel (pearl, electric blue, orange bolts). No grass fields, no plain square rooms. Every building and all infrastructure one of a kind; size can vary. Never a bare pod or dome.

## The 12 (owner's list)
Procedural noise, normal maps, roughness map, ambient occlusion, HDRI sky, soft shadows, planar reflection, subsurface scattering, particles, volumetric light, motion blur, colour grade.

## Added from other prompt sets
Metalness maps, clear coat, environment map via PMREM, emissive with selective bloom, ACES / neutral filmic tone mapping, Fresnel rim light, distance and height fog, caustics (liquid only), instancing (one InstancedMesh per part type, low draw calls), depth of field, adaptive quality, contact shadows, GPU particles, FOV kick and slight shake with speed. Add one technique at a time, look at a render, fix, then continue.

Sources: wertherobots.com/resources/realistic-3d-claude-code-threejs-prompts, free.johnsavageai.com/g/claude-12-game-graphics-prompts, github.com/stevenayman70/realistic-game-prompts, gist.github.com/codestellartech-sudo/db095802814bbd90679fdc242b50d4d6 (FFT ocean with JONSWAP spectrum).

## Terrain
- Heightmap from seeded fBm (fractal Brownian motion), ridged multifractal for peaks, domain warping to break up repetition.
- Erosion: thermal (talus angle) and hydraulic (droplet) passes.
- Splat mapping by slope and altitude; triplanar mapping so steep faces do not stretch.
- Baked cavity/height occlusion in vertex colour; aerial perspective for depth.
- LOD: dense near, coarse far. Vista assets (far ranges) frame the play space.

## Level and map design
Landmarks (a "weenie" visible from far off), sightlines, leading lines, framing of vistas, golden path and critical path, points of interest, silhouette first, negative space.

## Environment art and architecture
Four asset types: hero, modular kit, props, vista. Blockout, then proxy, then final. Trim sheets and tiling textures, decals, greebles, kitbashing, panel lines, bevels/chamfers, cantilevers, buttresses, ribs, trusses, gantries, cable runs, vents, antennae, holograms, light strips. Break the grid on purpose so a kit never shows. Each building gets its own silhouette, its own structural idea and its own moving part.
