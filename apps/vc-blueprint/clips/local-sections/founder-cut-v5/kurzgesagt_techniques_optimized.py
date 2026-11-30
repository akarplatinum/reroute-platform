#!/usr/bin/env python3
"""
Kurzgesagt Techniques - GAUNTLET-OPTIMIZED
Winning parameters from blind comparison loop
"""
from PIL import Image, ImageEnhance, ImageFilter
import numpy as np

# WINNING PARAMETERS (discovered via gauntlet loop)
SHARPNESS_STRENGTH = 1.5
SATURATION_FACTOR = 0.827  # Reduces oversaturation
BRIGHTNESS_FACTOR = 1.179  # Brightens to cinematic level

def apply_kurzgesagt_quality(img):
    """
    Apply all winning techniques in one pass
    Optimized for speed - single function call
    
    Args:
        img: PIL Image
    
    Returns:
        PIL Image with Kurzgesagt quality
    """
    # 1. Fix saturation (reduce by 0.827 factor)
    enhancer = ImageEnhance.Color(img)
    img = enhancer.enhance(SATURATION_FACTOR)
    
    # 2. Fix brightness (increase by 1.179 factor)
    enhancer = ImageEnhance.Brightness(img)
    img = enhancer.enhance(BRIGHTNESS_FACTOR)
    
    # 3. Apply sharpness (strength 1.5)
    enhancer = ImageEnhance.Sharpness(img)
    img = enhancer.enhance(SHARPNESS_STRENGTH)
    
    # 4. Clean edges for vector look
    img = img.filter(ImageFilter.EDGE_ENHANCE)
    
    return img


def apply_kurzgesagt_quality_fast(img_array):
    """
    Fast numpy version for batch processing
    
    Args:
        img_array: numpy array (H, W, 3) RGB
    
    Returns:
        numpy array with techniques applied
    """
    # Convert to PIL, apply, convert back
    img_pil = Image.fromarray(img_array.astype('uint8'))
    img_enhanced = apply_kurzgesagt_quality(img_pil)
    return np.array(img_enhanced)


# Convenience function for single-line integration
def enhance(img):
    """Single function call to apply all Kurzgesagt techniques"""
    return apply_kurzgesagt_quality(img)


if __name__ == "__main__":
    """
    Test the optimized techniques
    """
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python3 kurzgesagt_techniques_optimized.py input.png output.png")
        sys.exit(1)
    
    input_path = sys.argv[1]
    output_path = sys.argv[2]
    
    # Load and enhance
    img = Image.open(input_path)
    img_enhanced = apply_kurzgesagt_quality(img)
    img_enhanced.save(output_path)
    
    print(f"✓ Enhanced {input_path} → {output_path}")
    print(f"  Applied:")
    print(f"    - Sharpness: {SHARPNESS_STRENGTH}")
    print(f"    - Saturation: {SATURATION_FACTOR}")
    print(f"    - Brightness: {BRIGHTNESS_FACTOR}")
