"""
Nova Drifter - 小行星生存射击游戏
一款基于物理的太空射击游戏，包含旋转、惯性、小行星分裂等经典机制
"""

import pygame
import random
import math
from enum import Enum

pygame.init()

SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
FPS = 60

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
RED = (255, 0, 0)
CYAN = (0, 255, 255)
GRAY = (128, 128, 128)

def get_chinese_font(size):
    """获取支持中文的字体"""
    chinese_fonts = ['simhei', 'microsoftyahei', 'simsun', 'fangsong']
    for font_name in chinese_fonts:
        try:
            font = pygame.font.SysFont(font_name, size)
            test_surface = font.render("测试", True, WHITE)
            if test_surface.get_width() > 10:
                return font
        except:
            continue
    return pygame.font.Font(None, size)

class GameState(Enum):
    MENU = 1
    PLAYING = 2
    GAME_OVER = 3


class Particle:
    """粒子效果类 - 用于碰撞和爆炸效果"""
    
    def __init__(self, x, y, color=WHITE):
        self.pos = pygame.math.Vector2(x, y)
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(50, 150)
        self.vel = pygame.math.Vector2(math.cos(angle) * speed, math.sin(angle) * speed)
        self.color = color
        self.lifetime = random.uniform(0.3, 0.8)
        self.age = 0
        self.size = random.randint(2, 4)
    
    def update(self, dt):
        self.pos += self.vel * dt
        self.age += dt
        return self.age < self.lifetime
    
    def draw(self, screen):
        alpha = 1 - (self.age / self.lifetime)
        size = max(1, int(self.size * alpha))
        color = tuple(int(c * alpha) for c in self.color)
        pygame.draw.circle(screen, color, (int(self.pos.x), int(self.pos.y)), size)


class Bullet:
    """子弹类"""
    
    def __init__(self, x, y, angle):
        self.pos = pygame.math.Vector2(x, y)
        speed = 400
        self.vel = pygame.math.Vector2(
            math.cos(angle) * speed,
            math.sin(angle) * speed
        )
        self.radius = 3
        self.lifetime = 4.0
        self.age = 0
    
    def update(self, dt):
        self.pos += self.vel * dt
        self.age += dt
        return self.age < self.lifetime
    
    def is_off_screen(self):
        margin = 50
        return (self.pos.x < -margin or self.pos.x > SCREEN_WIDTH + margin or
                self.pos.y < -margin or self.pos.y > SCREEN_HEIGHT + margin)
    
    def draw(self, screen):
        pygame.draw.circle(screen, CYAN, (int(self.pos.x), int(self.pos.y)), self.radius)
        trail_end = self.pos - self.vel.normalize() * 8
        pygame.draw.line(screen, CYAN, (int(self.pos.x), int(self.pos.y)),
                        (int(trail_end.x), int(trail_end.y)), 2)


class Asteroid:
    """小行星类"""
    
    SIZES = {
        'large': {'radius': 30, 'score': 20},
        'medium': {'radius': 20, 'score': 50},
        'small': {'radius': 10, 'score': 100}
    }
    
    def __init__(self, x, y, size='large'):
        self.pos = pygame.math.Vector2(x, y)
        self.size = size
        self.radius = self.SIZES[size]['radius']
        self.score = self.SIZES[size]['score']
        
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(30, 80)
        self.vel = pygame.math.Vector2(
            math.cos(angle) * speed,
            math.sin(angle) * speed
        )
        
        self.rotation = random.uniform(0, 2 * math.pi)
        self.rotation_speed = random.uniform(-2, 2)
        
        self.vertices = self._generate_vertices()
        self.color = (139, 119, 101)
        self.highlight_color = (180, 160, 140)
    
    def _generate_vertices(self):
        """生成不规则多边形顶点"""
        num_vertices = random.randint(7, 12)
        vertices = []
        for i in range(num_vertices):
            angle = (i / num_vertices) * 2 * math.pi
            offset = random.uniform(0.6, 1.0)
            r = self.radius * offset
            vertices.append((angle, r))
        return vertices
    
    def update(self, dt):
        self.pos += self.vel * dt
        self.rotation += self.rotation_speed * dt
        
        if self.pos.x < -self.radius:
            self.pos.x = SCREEN_WIDTH + self.radius
        elif self.pos.x > SCREEN_WIDTH + self.radius:
            self.pos.x = -self.radius
        if self.pos.y < -self.radius:
            self.pos.y = SCREEN_HEIGHT + self.radius
        elif self.pos.y > SCREEN_HEIGHT + self.radius:
            self.pos.y = -self.radius
    
    def draw(self, screen):
        points = []
        for angle, r in self.vertices:
            x = self.pos.x + math.cos(angle + self.rotation) * r
            y = self.pos.y + math.sin(angle + self.rotation) * r
            points.append((x, y))
        
        pygame.draw.polygon(screen, self.color, points)
        pygame.draw.polygon(screen, self.highlight_color, points, 2)
    
    def split(self):
        """分裂成更小的小行星"""
        if self.size == 'large':
            new_size = 'medium'
        elif self.size == 'medium':
            new_size = 'small'
        else:
            return []
        
        new_asteroids = []
        for _ in range(2):
            angle = random.uniform(0, 2 * math.pi)
            offset = self.radius * 0.5
            new_x = self.pos.x + math.cos(angle) * offset
            new_y = self.pos.y + math.sin(angle) * offset
            new_asteroids.append(Asteroid(new_x, new_y, new_size))
        
        return new_asteroids


class Player:
    """玩家飞船类"""
    
    def __init__(self):
        self.reset()
    
    def reset(self):
        self.pos = pygame.math.Vector2(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
        self.vel = pygame.math.Vector2(0, 0)
        self.angle = -math.pi / 2
        self.radius = 15
        self.lives = 3
        self.score = 0
        
        self.rotation_speed = 4.0
        self.acceleration = 200
        self.max_speed = 300
        self.friction = 0.99
        
        self.is_thrusting = False
        self.thrust_time = 0
        
        self.invincible = False
        self.invincible_time = 0
        self.invincible_duration = 3.0
        self.visible = True
        self.blink_timer = 0
        
        self.shoot_cooldown = 0
        self.shoot_delay = 0.3
    
    def update(self, dt, keys):
        if keys[pygame.K_LEFT]:
            self.angle -= self.rotation_speed * dt
        if keys[pygame.K_RIGHT]:
            self.angle += self.rotation_speed * dt
        
        self.is_thrusting = keys[pygame.K_UP]
        if self.is_thrusting:
            thrust = pygame.math.Vector2(
                math.cos(self.angle) * self.acceleration,
                math.sin(self.angle) * self.acceleration
            )
            self.vel += thrust * dt
            self.thrust_time += dt
        else:
            self.thrust_time = 0
        
        if self.vel.length() > self.max_speed:
            self.vel = self.vel.normalize() * self.max_speed
        
        self.vel *= self.friction
        self.pos += self.vel * dt
        
        margin = self.radius
        self.pos.x = max(margin, min(SCREEN_WIDTH - margin, self.pos.x))
        self.pos.y = max(margin, min(SCREEN_HEIGHT - margin, self.pos.y))
        
        if self.invincible:
            self.invincible_time += dt
            self.blink_timer += dt
            if self.blink_timer >= 0.1:
                self.visible = not self.visible
                self.blink_timer = 0
            if self.invincible_time >= self.invincible_duration:
                self.invincible = False
                self.visible = True
        else:
            self.visible = True
        
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= dt
    
    def shoot(self):
        if self.shoot_cooldown <= 0:
            self.shoot_cooldown = self.shoot_delay
            offset = self.radius + 5
            x = self.pos.x + math.cos(self.angle) * offset
            y = self.pos.y + math.sin(self.angle) * offset
            return Bullet(x, y, self.angle)
        return None
    
    def hit(self):
        if not self.invincible:
            self.lives -= 1
            self.invincible = True
            self.invincible_time = 0
            self.pos = pygame.math.Vector2(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
            self.vel = pygame.math.Vector2(0, 0)
            return True
        return False
    
    def draw(self, screen):
        if not self.visible:
            return
        
        points = []
        ship_points = [
            (self.radius, 0),
            (-self.radius * 0.7, -self.radius * 0.6),
            (-self.radius * 0.4, 0),
            (-self.radius * 0.7, self.radius * 0.6)
        ]
        
        for px, py in ship_points:
            x = self.pos.x + math.cos(self.angle) * px - math.sin(self.angle) * py
            y = self.pos.y + math.sin(self.angle) * px + math.cos(self.angle) * py
            points.append((x, y))
        
        pygame.draw.polygon(screen, WHITE, points)
        pygame.draw.polygon(screen, CYAN, points, 2)
        
        if self.is_thrusting:
            flame_size = 8 + math.sin(self.thrust_time * 20) * 3
            flame_points = [
                (-self.radius * 0.4, -self.radius * 0.3),
                (-self.radius * 0.4 - flame_size, 0),
                (-self.radius * 0.4, self.radius * 0.3)
            ]
            
            flame_transformed = []
            for px, py in flame_points:
                x = self.pos.x + math.cos(self.angle) * px - math.sin(self.angle) * py
                y = self.pos.y + math.sin(self.angle) * px + math.cos(self.angle) * py
                flame_transformed.append((x, y))
            
            pygame.draw.polygon(screen, ORANGE, flame_transformed)
            
            inner_flame_size = flame_size * 0.6
            inner_flame_points = [
                (-self.radius * 0.4, -self.radius * 0.15),
                (-self.radius * 0.4 - inner_flame_size, 0),
                (-self.radius * 0.4, self.radius * 0.15)
            ]
            
            inner_flame_transformed = []
            for px, py in inner_flame_points:
                x = self.pos.x + math.cos(self.angle) * px - math.sin(self.angle) * py
                y = self.pos.y + math.sin(self.angle) * px + math.cos(self.angle) * py
                inner_flame_transformed.append((x, y))
            
            pygame.draw.polygon(screen, YELLOW, inner_flame_transformed)


class GameStateManager:
    """游戏状态管理器"""
    
    def __init__(self):
        self.state = GameState.MENU
        self.player = Player()
        self.asteroids = []
        self.bullets = []
        self.particles = []
        self.stars = self._generate_stars()
        self.final_score = 0
    
    def _generate_stars(self):
        """生成背景星空"""
        stars = []
        for _ in range(150):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            brightness = random.randint(100, 255)
            size = random.choice([1, 1, 1, 2])
            twinkle_speed = random.uniform(1, 3)
            twinkle_offset = random.uniform(0, 2 * math.pi)
            stars.append({
                'x': x, 'y': y, 'brightness': brightness,
                'size': size, 'twinkle_speed': twinkle_speed,
                'twinkle_offset': twinkle_offset
            })
        return stars
    
    def _spawn_asteroids(self):
        """生成初始小行星"""
        self.asteroids = []
        num_asteroids = random.randint(3, 5)
        
        for _ in range(num_asteroids):
            while True:
                x = random.randint(50, SCREEN_WIDTH - 50)
                y = random.randint(50, SCREEN_HEIGHT - 50)
                
                dist_to_center = math.sqrt(
                    (x - SCREEN_WIDTH / 2) ** 2 + (y - SCREEN_HEIGHT / 2) ** 2
                )
                
                if dist_to_center > 150:
                    overlapping = False
                    for asteroid in self.asteroids:
                        dist = math.sqrt((x - asteroid.pos.x) ** 2 + (y - asteroid.pos.y) ** 2)
                        if dist < 80:
                            overlapping = True
                            break
                    
                    if not overlapping:
                        self.asteroids.append(Asteroid(x, y, 'large'))
                        break
    
    def start_game(self):
        """开始新游戏"""
        self.state = GameState.PLAYING
        self.player.reset()
        self.asteroids = []
        self.bullets = []
        self.particles = []
        self._spawn_asteroids()
    
    def game_over(self):
        """游戏结束"""
        self.state = GameState.GAME_OVER
        self.final_score = self.player.score
    
    def update(self, dt, keys, time):
        """更新游戏状态"""
        if self.state == GameState.PLAYING:
            self.player.update(dt, keys)
            
            for bullet in self.bullets[:]:
                if not bullet.update(dt) or bullet.is_off_screen():
                    self.bullets.remove(bullet)
            
            for asteroid in self.asteroids:
                asteroid.update(dt)
            
            for particle in self.particles[:]:
                if not particle.update(dt):
                    self.particles.remove(particle)
            
            self._check_collisions()
            
            if len(self.asteroids) == 0:
                self._spawn_asteroids()
    
    def _check_collisions(self):
        """检测碰撞"""
        for bullet in self.bullets[:]:
            for asteroid in self.asteroids[:]:
                dist = bullet.pos.distance_to(asteroid.pos)
                if dist < bullet.radius + asteroid.radius:
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    if asteroid in self.asteroids:
                        self.asteroids.remove(asteroid)
                        self.player.score += asteroid.score
                        
                        for _ in range(8):
                            self.particles.append(
                                Particle(asteroid.pos.x, asteroid.pos.y, ORANGE)
                            )
                        
                        new_asteroids = asteroid.split()
                        self.asteroids.extend(new_asteroids)
                    break
        
        for asteroid in self.asteroids:
            dist = self.player.pos.distance_to(asteroid.pos)
            if dist < self.player.radius + asteroid.radius:
                if self.player.hit():
                    for _ in range(15):
                        self.particles.append(
                            Particle(self.player.pos.x, self.player.pos.y, RED)
                        )
                    
                    if self.player.lives <= 0:
                        self.game_over()
                break
    
    def handle_shoot(self):
        """处理射击"""
        if self.state == GameState.PLAYING:
            bullet = self.player.shoot()
            if bullet:
                self.bullets.append(bullet)
    
    def draw(self, screen, time):
        """渲染游戏"""
        screen.fill(BLACK)
        
        for star in self.stars:
            twinkle = math.sin(time * star['twinkle_speed'] + star['twinkle_offset'])
            brightness = int(star['brightness'] * (0.5 + 0.5 * twinkle))
            brightness = max(50, min(255, brightness))
            color = (brightness, brightness, brightness)
            pygame.draw.circle(screen, color, (star['x'], star['y']), star['size'])
        
        if self.state == GameState.MENU:
            self._draw_menu(screen)
        elif self.state == GameState.PLAYING:
            self._draw_game(screen)
        elif self.state == GameState.GAME_OVER:
            self._draw_game(screen)
            self._draw_game_over(screen)
    
    def _draw_menu(self, screen):
        """绘制菜单"""
        font_large = pygame.font.Font(None, 72)
        font_medium = get_chinese_font(32)
        
        title = font_large.render("NOVA DRIFTER", True, CYAN)
        title_rect = title.get_rect(center=(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 3))
        screen.blit(title, title_rect)
        
        subtitle = font_medium.render("小行星生存射击游戏", True, WHITE)
        subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 3 + 50))
        screen.blit(subtitle, subtitle_rect)
        
        prompt = font_medium.render("按任意键开始游戏", True, YELLOW)
        prompt_rect = prompt.get_rect(center=(SCREEN_WIDTH / 2, SCREEN_HEIGHT * 2 / 3))
        
        if int(pygame.time.get_ticks() / 500) % 2 == 0:
            screen.blit(prompt, prompt_rect)
        
        controls = [
            "控制说明:",
            "← → 旋转飞船",
            "↑ 推进加速",
            "空格 发射子弹"
        ]
        
        font_small = get_chinese_font(24)
        for i, text in enumerate(controls):
            control_text = font_small.render(text, True, GRAY)
            control_rect = control_text.get_rect(center=(SCREEN_WIDTH / 2, SCREEN_HEIGHT * 3 / 4 + i * 25))
            screen.blit(control_text, control_rect)
    
    def _draw_game(self, screen):
        """绘制游戏画面"""
        for particle in self.particles:
            particle.draw(screen)
        
        for bullet in self.bullets:
            bullet.draw(screen)
        
        for asteroid in self.asteroids:
            asteroid.draw(screen)
        
        self.player.draw(screen)
        
        font = get_chinese_font(28)
        score_text = font.render(f"得分: {self.player.score}", True, WHITE)
        screen.blit(score_text, (20, 20))
        
        lives_text = font.render(f"生命: {self.player.lives}", True, WHITE)
        screen.blit(lives_text, (20, 55))
    
    def _draw_game_over(self, screen):
        """绘制游戏结束画面"""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(180)
        overlay.fill(BLACK)
        screen.blit(overlay, (0, 0))
        
        font_large = pygame.font.Font(None, 72)
        font_medium = get_chinese_font(32)
        
        game_over_text = font_large.render("GAME OVER", True, RED)
        game_over_rect = game_over_text.get_rect(center=(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 3))
        screen.blit(game_over_text, game_over_rect)
        
        score_text = font_medium.render(f"最终得分: {self.final_score}", True, YELLOW)
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2))
        screen.blit(score_text, score_rect)
        
        restart_text = font_medium.render("按 R 重新开始 / 按 Q 退出", True, WHITE)
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH / 2, SCREEN_HEIGHT * 2 / 3))
        screen.blit(restart_text, restart_rect)


def main():
    """主函数"""
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Nova Drifter - 小行星生存射击游戏")
    clock = pygame.time.Clock()
    
    game = GameStateManager()
    running = True
    
    while running:
        dt = clock.tick(FPS) / 1000.0
        current_time = pygame.time.get_ticks() / 1000.0
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            if event.type == pygame.KEYDOWN:
                if game.state == GameState.MENU:
                    game.start_game()
                
                elif game.state == GameState.PLAYING:
                    if event.key == pygame.K_SPACE:
                        game.handle_shoot()
                
                elif game.state == GameState.GAME_OVER:
                    if event.key == pygame.K_r:
                        game.start_game()
                    elif event.key == pygame.K_q:
                        running = False
        
        keys = pygame.key.get_pressed()
        game.update(dt, keys, current_time)
        game.draw(screen, current_time)
        
        pygame.display.flip()
    
    pygame.quit()


if __name__ == "__main__":
    main()
