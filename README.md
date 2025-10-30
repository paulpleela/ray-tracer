# Python Ray Tracer - Iterative Implementation and Evaluation

A fully self-contained **ray tracer built from scratch in Python**, developed as part of my major project for *COSC3000: Visualization, Computer Graphics & Data Analysis*.

This project incrementally implements the core components of a ray tracer, including lighting, reflection, refraction, textures, and bump mapping, entirely using fundamental mathematics and no external rendering engines.

---

## Features

### **Iteration 1 – Core Ray Tracing**
- Sphere and plane intersection geometry  
- Phong reflection model (ambient, diffuse, specular lighting)  
- Shadows and recursive reflections  
- Interactive Tkinter GUI for yaw/pitch camera control  
- Matplotlib 3D ray-path visualization  

### **Iteration 2 – Reflective and Transmissive Materials**
- Fresnel reflectance using Schlick’s approximation  
- Refraction with Snell’s Law  
- Total internal reflection  
- Adjustable refractive index per material  

### **Iteration 3 – Textures and Surface Detail**
- Bitmap texture mapping (UV projection)  
- Procedural checkerboard and stripe textures  
- Bump mapping using grayscale height fields  

---

## Technical Overview

- **Language:** Python 3  
- **Libraries:** `numpy`, `tkinter`, `Pillow (PIL)`  
- **Rendering method:** Recursive ray tracing (CPU-based)  
- **Resolution:** 300×200 (configurable)  
- **Max recursion depth:** 2 (configurable)  

The renderer supports reflective, refractive, and textured surfaces and outputs images interactively via a simple GUI.

---

## Example Output
Rendered example:


*(Shows reflections, refractions, and bump-mapped surfaces.)*

---

## How to Run

1. Clone the repository:
   ```bash
   git clone https://github.com/paulpleela/ray-tracer.git
   cd ray-tracer/src

2. Install dependencies:

    ```bash
    pip install numpy pillow matplotlib


3. Run the ray tracer:

    ```bash
    python raytracer.py


4. Adjust the Yaw and Pitch sliders in the GUI and click Render to explore the scene interactively.

---

## Report
The full report, *“Iterative Implementation and Evaluation of a Basic Ray Tracer”* is available in docs/Major_Project_Report.pdf
.
It details the mathematical foundations, implementation steps, and results from each development iteration.


