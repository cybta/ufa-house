import {
  EffectComposer,
  Bloom,
  N8AO,
  ToneMapping,
  Vignette,
} from '@react-three/postprocessing';
import { ToneMappingMode } from 'postprocessing';
import type { LightingPreset } from '../data/lightingPresets';

// Post-processing chain, in order:
// 1. N8AO: ambient occlusion (contact shadows in corners, under furniture,
//    where walls meet) - the biggest single realism gain for interiors
// 2. Bloom: high threshold so only GlowStrip emissives bloom, not sunlit surfaces
// 3. AgX tone mapping: filmic, keeps bright windows from clipping to flat white
//    and avoids ACES' oversaturated hues
// 4. Light vignette, like a real lens
export const PostEffects = ({ lighting }: { lighting: LightingPreset }) => (
  <EffectComposer multisampling={4} enableNormalPass={false}>
    <N8AO
      quality="medium"
      aoRadius={1}
      distanceFalloff={0.6}
      intensity={lighting.ao.intensity}
      color={lighting.ao.color}
      halfRes
      depthAwareUpsampling
    />
    <Bloom mipmapBlur luminanceThreshold={4} intensity={1.2} radius={0.6} />
    <ToneMapping mode={ToneMappingMode.AGX} />
    <Vignette offset={0.3} darkness={0.35} />
  </EffectComposer>
);
