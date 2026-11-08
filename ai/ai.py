# ai_generator.py - مولد الصور والفيديوهات بالذكاء الاصطناعي
import os
import uuid
import random
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import cv2
import json

class AIGenerator:
    """مولد المحتوى بالذكاء الاصطناعي"""

    def __init__(self):
        self.output_dir = os.path.join(os.path.dirname(__file__), 'generated')
        self.image_dir = os.path.join(self.output_dir, 'images')
        self.video_dir = os.path.join(self.output_dir, 'videos')
        os.makedirs(self.image_dir, exist_ok=True)
        os.makedirs(self.video_dir, exist_ok=True)

    def generate_image(self, prompt):
        """
        توليد صورة بالذكاء الاصطناعي
        - يستخدم Stable Diffusion إذا كان متاحاً
        - أو يولد صورة برمجية كخيار بديل
        """
        try:
            # الخيار 1: استخدام Stable Diffusion (إذا كان مثبتاً)
            try:
                from diffusers import StableDiffusionPipeline
                import torch
                pipe = StableDiffusionPipeline.from_pretrained(
                    "runwayml/stable-diffusion-v1-5",
                    torch_dtype=torch.float16
                )
                pipe = pipe.to("cuda")
                filename = f"ai_{uuid.uuid4().hex[:8]}.png"
                filepath = os.path.join(self.image_dir, filename)
                image = pipe(prompt, num_inference_steps=20).images[0]
                image.save(filepath)
                return {
                    'success': True,
                    'message': 'تم توليد الصورة بنجاح (Stable Diffusion)',
                    'filename': filename,
                    'path': f'/generated/images/{filename}',
                    'prompt': prompt
                }
            except ImportError:
                pass  # Stable Diffusion غير مثبت، نستخدم الخيار البديل

            # الخيار 2: توليد صورة برمجية (بدون مكتبات AI ثقيلة)
            return self._generate_programmatic_image(prompt)

        except Exception as e:
            return {'success': False, 'message': f'خطأ: {str(e)}'}

    def _generate_programmatic_image(self, prompt):
        """توليد صورة برمجية بناءً على الوصف"""
        width, height = 1024, 576
        img = Image.new('RGB', (width, height), color=self._get_random_bg())
        draw = ImageDraw.Draw(img)

        # رسم عناصر عشوائية بناءً على الوصف
        for _ in range(random.randint(5, 15)):
            shape_type = random.choice(['circle', 'rectangle', 'triangle'])
            color = self._get_random_color()
            x, y = random.randint(0, width), random.randint(0, height)
            size = random.randint(50, 200)

            if shape_type == 'circle':
                draw.ellipse([x, y, x+size, y+size], fill=color, outline=None)
            elif shape_type == 'rectangle':
                draw.rectangle([x, y, x+size, y+size//2], fill=color, outline=None)
            else:
                draw.polygon([
                    (x, y+size), (x+size//2, y), (x+size, y+size)
                ], fill=color)

        # إضافة نص الوصف
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 36)
        except:
            font = ImageFont.load_default()

        # خلفية نص
        bbox = draw.textbbox((0, 0), prompt, font=font)
        text_w = bbox[2] - bbox[0]
        draw.rectangle(
            [width//2 - text_w//2 - 20, height - 80, width//2 + text_w//2 + 20, height - 20],
            fill=(0, 0, 0, 180)
        )
        draw.text((width//2 - text_w//2, height - 75), prompt, fill=(255, 255, 255), font=font)

        filename = f"ai_{uuid.uuid4().hex[:8]}.png"
        filepath = os.path.join(self.image_dir, filename)
        img.save(filepath)

        return {
            'success': True,
            'message': 'تم توليد الصورة بنجاح (برمجي)',
            'filename': filename,
            'path': f'/generated/images/{filename}',
            'prompt': prompt
        }

    def generate_video(self, prompt):
        """
        توليد فيديو بالذكاء الاصطناعي
        - يستخدم ModelScope إذا كان متاحاً
        - أو يولد فيديو متحرك كخيار بديل
        """
        try:
            # الخيار 1: استخدام ModelScope (إذا كان مثبتاً)
            try:
                from diffusers import DiffusionPipeline
                pipe = DiffusionPipeline.from_pretrained(
                    "damo-vilab/text-to-video-ms-1.7b",
                    torch_dtype=torch.float16, variant="fp16"
                )
                pipe.enable_model_cpu_offload()
                filename = f"ai_{uuid.uuid4().hex[:8]}.mp4"
                filepath = os.path.join(self.video_dir, filename)
                video_frames = pipe(prompt, num_frames=16).frames[0]
                # حفظ الفيديو
                from moviepy.editor import ImageSequenceClip
                clip = ImageSequenceClip(video_frames, fps=8)
                clip.write_videofile(filepath)
                return {
                    'success': True,
                    'message': 'تم توليد الفيديو (ModelScope)',
                    'filename': filename,
                    'path': f'/generated/videos/{filename}'
                }
            except ImportError:
                pass

            # الخيار 2: توليد فيديو متحرك برمجياً
            return self._generate_programmatic_video(prompt)

        except Exception as e:
            return {'success': False, 'message': f'خطأ: {str(e)}'}

    def _generate_programmatic_video(self, prompt):
        """توليد فيديو متحرك برمجياً"""
        filename = f"ai_{uuid.uuid4().hex[:8]}.mp4"
        filepath = os.path.join(self.video_dir, filename)

        # إنشاء فيديو 5 ثوانٍ
        fps = 30
        duration = 5
        width, height = 640, 360
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(filepath, fourcc, fps, (width, height))

        for frame in range(fps * duration):
            img = np.zeros((height, width, 3), dtype=np.uint8)
            # خلفية متدرجة
            t = frame / (fps * duration)
            for y in range(height):
                r = int(255 * (y / height) * (0.5 + 0.5 * np.sin(t * 2 * np.pi)))
                g = int(255 * (y / height) * (0.5 + 0.5 * np.cos(t * 2 * np.pi)))
                b = int(255 * (1 - y / height))
                img[y, :] = [b, g, r]

            # أشكال متحركة
            cx = int(width/2 + width/3 * np.sin(t * 4 * np.pi))
            cy = int(height/2 + height/3 * np.cos(t * 3 * np.pi))
            cv2.circle(img, (cx, cy), 50, (255, 255, 255), -1)

            # نص
            cv2.putText(img, prompt[:30], (20, height-30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            out.write(img)

        out.release()
        return {
            'success': True,
            'message': 'تم توليد الفيديو برمجياً',
            'filename': filename,
            'path': f'/generated/videos/{filename}',
            'prompt': prompt
        }

    def generate_course_thumbnail(self, course_title, course_icon='💻'):
        """توليد صورة مصغرة لكورس"""
        prompt = f"Professional course thumbnail for {course_title} {course_icon}, modern design, tech education"
        return self.generate_image(prompt)

    def _get_random_bg(self):
        colors = [(10, 10, 26), (26, 26, 62), (15, 15, 40), (20, 10, 40)]
        return random.choice(colors)

    def _get_random_color(self):
        return (random.randint(50, 255), random.randint(50, 255), random.randint(50, 255))