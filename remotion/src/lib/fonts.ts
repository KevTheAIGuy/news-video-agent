import { loadFont } from "@remotion/google-fonts/Inter";

// Single Inter family used across every composition, loaded with the weights
// the prompts call for (400 body, 600 medium, 700 semibold, 800 black).
export const { fontFamily } = loadFont("normal", {
  weights: ["400", "600", "700", "800"],
  subsets: ["latin"],
});
