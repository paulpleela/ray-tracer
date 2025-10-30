import numpy as np
import math
import tkinter as tk
from PIL import Image, ImageTk

# Settings
WIDTH, HEIGHT = 300, 200
ASPECT_RATIO = WIDTH / HEIGHT
FOV = math.pi / 3
MAX_DEPTH = 2
EPSILON = 1e-5

# Light and scene setup
light_pos = np.array([5, 5, -10])
light_color = np.array([1, 1, 1])
ambient_light = 0.25
background_color = np.array([0.2, 0.7, 1.0])

def load_texture(path):
    img = Image.open(path).convert("RGB")
    return np.array(img) / 255.0

def sample_texture(texture, u, v):
    h, w, _ = texture.shape
    u = u % 1.0
    v = v % 1.0
    x = int(u * w)
    y = int((1 - v) * h)
    return texture[y % h, x % w]

def get_sphere_uv(normal):
    x, y, z = normal
    y = np.clip(y, -1.0, 1.0)  # Clamp to valid arcsin domain
    u = 0.5 + (np.arctan2(z, x) / (2 * np.pi))
    v = 0.5 - (np.arcsin(y) / np.pi)
    return u, v

def get_plane_uv(hit_point, scale=1.0):
    u = hit_point[0] * scale
    v = hit_point[2] * scale
    return u % 1.0, v % 1.0

class Sphere:
    def __init__(self, center, radius, color, specular=50, reflective=0.5, refractive_index=1.5, texture=None, bump_map=None):
        self.center = np.array(center)
        self.radius = radius
        self.color = np.array(color)
        self.specular = specular
        self.reflective = reflective
        self.refractive_index = refractive_index
        self.texture = texture
        self.bump_map = bump_map

    def intersect(self, origin, direction):
        L = self.center - origin
        tca = np.dot(L, direction)
        d2 = np.dot(L, L) - tca * tca
        r2 = self.radius * self.radius
        if d2 > r2:
            return None
        thc = math.sqrt(r2 - d2)
        t0 = tca - thc
        t1 = tca + thc
        if t0 < 0 and t1 < 0:
            return None
        t = t0 if t0 > 0 else t1
        hit = origin + direction * t
        normal = (hit - self.center) / self.radius
        if self.bump_map is not None:
            u, v = get_sphere_uv(normal)
            # Create tangent and bitangent from UV mapping on a sphere
            tangent = normalize(np.cross(np.array([0, 1, 0]), normal))
            if np.linalg.norm(tangent) < 1e-3:
                tangent = np.array([1, 0, 0])
            bitangent = normalize(np.cross(normal, tangent))
            normal = get_bump_normal(u, v, self.bump_map, normal, tangent, bitangent, scale=0.3)
        color = self.color
        if self.texture is not None:
            u, v = get_sphere_uv(normal)
            if isinstance(self.texture, str) and self.texture == "checker":
                color = checker_uv_texture(u, v, scale=10)
            else:
                color = sample_texture(self.texture, u, v)
        return (t, hit, normal, color, self.specular, self.reflective, self.refractive_index)

class Plane:
    def __init__(self, point, normal, color, specular=10, reflective=0.3, refractive_index=1.5, texture=None):
        self.point = np.array(point)
        self.normal = np.array(normal) / np.linalg.norm(normal)
        self.color = np.array(color)
        self.specular = specular
        self.reflective = reflective
        self.refractive_index = refractive_index
        self.texture = texture

    def intersect(self, origin, direction):
        denom = np.dot(direction, self.normal)
        if abs(denom) < 1e-6:
            return None
        t = np.dot(self.point - origin, self.normal) / denom
        if t < 0:
            return None
        hit = origin + t * direction
        color = self.color
        if self.texture is not None:
            u, v = get_plane_uv(hit, scale=0.5)
            color = sample_texture(self.texture, u, v)
        return (t, hit, self.normal, color, self.specular, self.reflective, self.refractive_index)

ball_tex = load_texture("ball.jpg")
water_tex = load_texture("water2.jpg")

def checker_uv_texture(u, v, scale=10):
    check_u = int(u * scale) % 2
    check_v = int(v * scale) % 2
    return np.array([1, 1, 1]) if (check_u + check_v) % 2 == 0 else np.array([0, 0, 0])

def load_bump_map(path):
    img = Image.open(path).convert("L")  # Grayscale
    return img

bump_map = load_bump_map("bump2.jpg")

objects = [
    Sphere([0, 1, -3], 1, [1, 0, 0], specular=10, reflective=0.1, refractive_index=1.0, texture=ball_tex),
    Sphere([2, 1, -4], 1, [0, 1, 0], specular=10, reflective=0.1, refractive_index=1.0, bump_map=bump_map),
    Sphere([-2, 1, -4], 1, [0, 0, 1], specular=10, reflective=0.2, refractive_index=0.7, texture="checker"),
    Plane([0, 0.5, 0], [0, 1, 0], [0.8, 0.8, 0.8], specular=200, reflective=0.5, refractive_index=1.5, texture=water_tex)
]

def reflect(I, N):
    return I - 2 * np.dot(I, N) * N

def refract(I, N, refractive_index1, refractive_index2):
    cosi = max(-1.0, min(1.0, np.dot(I, N)))
    etai, etat = refractive_index1, refractive_index2
    if cosi > 0:
        etai, etat = etat, etai
        N = -N
    eta = etai / etat
    k = 1 - eta**2 * (1 - cosi**2)
    if k < 0:
        return None
    return eta * I + (eta * cosi - math.sqrt(k)) * N

def get_bump_normal(u, v, bump_map, normal, tangent, bitangent, scale=3.0):
    width, height = bump_map.size
    du = 1.0 / width
    dv = 1.0 / height

    u1 = min(max(u, 0.0), 1.0)
    v1 = min(max(v, 0.0), 1.0)
    u2 = min(max(u + du, 0.0), 1.0)
    v2 = min(max(v + dv, 0.0), 1.0)

    x1 = min(int(u1 * width), width - 1)
    y1 = min(int((1 - v1) * height), height - 1)
    x2 = min(int(u2 * width), width - 1)
    y2 = min(int((1 - v1) * height), height - 1)
    x3 = min(int(u1 * width), width - 1)
    y3 = min(int((1 - v2) * height), height - 1)

    h = bump_map.getpixel((x1, y1)) / 255.0
    h_u = bump_map.getpixel((x2, y2)) / 255.0
    h_v = bump_map.getpixel((x3, y3)) / 255.0

    dh_u = h_u - h
    dh_v = h_v - h

    bump_normal = normalize(
        normal + scale * (dh_u * tangent + dh_v * bitangent)
    )

    return bump_normal

def trace_ray(origin, direction, depth=0, refr_index=1.0):
    if depth > MAX_DEPTH:
        return background_color

    nearest_t = float('inf')
    hit_obj, hit_info = None, None

    for obj in objects:
        result = obj.intersect(origin, direction)
        if result:
            t, hit, normal, color, specular, reflective, refractive_index = result
            if t < nearest_t:
                nearest_t = t
                hit_obj = obj
                hit_info = (hit, normal, color, specular, reflective, refractive_index)

    if hit_obj is None:
        return background_color

    hit, normal, color, specular, reflective, refractive_index = hit_info
    ambient = ambient_light * color

    shadow_origin = hit + normal * EPSILON
    shadow_dir = normalize(light_pos - shadow_origin)
    in_shadow = False
    for obj in objects:
        shadow_result = obj.intersect(shadow_origin, shadow_dir)
        if shadow_result:
            t_shadow, *_ = shadow_result
            if t_shadow < np.linalg.norm(light_pos - shadow_origin):
                in_shadow = True
                break

    light_dir = normalize(light_pos - hit)
    view_dir = -direction
    diffuse = max(np.dot(normal, light_dir), 0)
    reflect_dir = reflect(-light_dir, normal)
    spec = max(np.dot(view_dir, reflect_dir), 0) ** specular

    diffuse_color = diffuse * color * light_color
    specular_color = spec * light_color

    local_color = ambient + (0 if in_shadow else diffuse_color + specular_color)

    reflected_color = np.zeros(3)
    if reflective > 0:
        reflect_dir = reflect(direction, normal)
        reflect_origin = hit + normal * EPSILON
        reflected_color = trace_ray(reflect_origin, reflect_dir, depth + 1, refr_index)

    refracted_color = np.zeros(3)
    if refractive_index != refr_index:
        refract_dir = refract(direction, normal, refr_index, refractive_index)
        if refract_dir is not None:
            refract_origin = hit - normal * EPSILON
            refracted_color = trace_ray(refract_origin, refract_dir, depth + 1, refractive_index)
        else:
            reflected_color = trace_ray(hit + normal * EPSILON, reflect(direction, normal), depth + 1, refr_index)

    cos_theta = max(np.dot(view_dir, normal), 0.0)
    r0 = ((refr_index - refractive_index) / (refr_index + refractive_index)) ** 2
    fresnel = r0 + (1 - r0) * (1 - cos_theta) ** 5

    color = local_color * (1 - reflective) + reflected_color * reflective
    color = color * (1 - fresnel) + refracted_color * fresnel

    return np.clip(color, 0, 1)

def get_camera_position(radius, yaw_deg, pitch_deg, center=np.array([0, 1, -3])):
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    x = center[0] + radius * math.cos(pitch) * math.cos(yaw)
    y = center[1] + radius * math.sin(pitch)
    z = center[2] + radius * math.cos(pitch) * math.sin(yaw)
    return np.array([x, y, z])

def render(camera_pos):
    image = np.zeros((HEIGHT, WIDTH, 3))
    center = np.array([0, 1, -3])
    forward = normalize(center - camera_pos)
    right = normalize(np.cross(forward, [0, 1, 0]))
    up = np.cross(right, forward)

    for y in range(HEIGHT):
        for x in range(WIDTH):
            px = (2 * (x + 0.5) / WIDTH - 1) * math.tan(FOV / 2) * ASPECT_RATIO
            py = (1 - 2 * (y + 0.5) / HEIGHT) * math.tan(FOV / 2)
            direction = normalize(forward + px * right + py * up)
            image[y, x] = trace_ray(camera_pos, direction)

    return image

def numpy_to_photoimage(np_img):
    img = Image.fromarray((np_img * 255).astype(np.uint8))
    return ImageTk.PhotoImage(img)

def on_render():
    yaw = yaw_slider.get()
    pitch = pitch_slider.get()
    camera_pos = get_camera_position(radius=7, yaw_deg=yaw, pitch_deg=pitch)
    render_button.config(state='disabled')
    status_label.config(text="Rendering...")
    root.update()
    img_np = render(camera_pos)
    photo = numpy_to_photoimage(img_np)
    canvas.config(width=WIDTH, height=HEIGHT)
    canvas.create_image(0, 0, anchor='nw', image=photo)
    canvas.image = photo
    status_label.config(text=f"Rendered at yaw={yaw}°, pitch={pitch}°")
    render_button.config(state='normal')

def normalize(v):
    return v / np.linalg.norm(v)

# UI setup
root = tk.Tk()
root.title("Ray Tracer")

yaw_slider = tk.Scale(root, from_=0, to=360, orient='horizontal', label='Yaw (degrees)')
yaw_slider.set(45)
yaw_slider.pack(fill='x', padx=10, pady=5)

pitch_slider = tk.Scale(root, from_=-89, to=89, orient='horizontal', label='Pitch (degrees)')
pitch_slider.set(10)
pitch_slider.pack(fill='x', padx=10, pady=5)

render_button = tk.Button(root, text="Render", command=on_render)
render_button.pack(pady=10)

status_label = tk.Label(root, text="Adjust sliders and click Render")
status_label.pack()

canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT)
canvas.pack()

root.mainloop()
