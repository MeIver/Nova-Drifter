import pygame
import math
import random
from pygame.math import Vector2

# 游戏状态枚举
class GameState:
    MENU = 0
    PLAYING = 1
    GAME_OVER = 2

# 配置常量
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
FPS = 60

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
YELLOW = (255, 255, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
GRAY = (100, 100, 100)
DARK_GRAY = (50, 50, 50)

class Player:
    def __init__(self):
        self.position = Vector2(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.velocity = Vector2(0, 0)
        self.rotation = -90  # 初始朝向屏幕上方
        self.rotation_speed = 200  # 度/秒
        self.thrust_power = 300
        self.max_speed = 400
        self.friction = 0.98
        self.radius = 15
        self.lives = 3
        self.invincible = False
        self.invincible_time = 0
        self.invincible_duration = 2  # 无敌持续时间（秒）
        self.thrusting = False
        self.thrust_flame_size = 0
        self.shoot_cooldown = 0.3
        self.last_shot_time = 0

    def update(self, dt, keys):
        # 处理旋转
        if keys[pygame.K_LEFT]:
            self.rotation -= self.rotation_speed * dt
        if keys[pygame.K_RIGHT]:
            self.rotation += self.rotation_speed * dt

        # 处理推进
        self.thrusting = keys[pygame.K_UP]
        if self.thrusting:
            rad = math.radians(self.rotation)
            thrust_vector = Vector2(math.cos(rad), math.sin(rad)) * self.thrust_power * dt
            self.velocity += thrust_vector
            self.thrust_flame_size = min(self.thrust_flame_size + dt * 5, 1)
        else:
            self.thrust_flame_size = max(self.thrust_flame_size - dt * 3, 0)

        # 应用摩擦力
        self.velocity *= self.friction

        # 限制最大速度
        if self.velocity.length() > self.max_speed:
            self.velocity.scale_to_length(self.max_speed)

        # 更新位置
        self.position += self.velocity * dt

        # 屏幕边界检测（玩家不能飞出屏幕）
        self.position.x = max(self.radius, min(SCREEN_WIDTH - self.radius, self.position.x))
        self.position.y = max(self.radius, min(SCREEN_HEIGHT - self.radius, self.position.y))

        # 更新无敌状态
        if self.invincible:
            self.invincible_time -= dt
            if self.invincible_time <= 0:
                self.invincible = False

    def shoot(self, current_time):
        if current_time - self.last_shot_time >= self.shoot_cooldown:
            self.last_shot_time = current_time
            rad = math.radians(self.rotation)
            bullet_pos = self.position + Vector2(math.cos(rad), math.sin(rad)) * (self.radius + 5)
            bullet_vel = Vector2(math.cos(rad), math.sin(rad)) * 500
            return Bullet(bullet_pos, bullet_vel)
        return None

    def reset(self):
        self.position = Vector2(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.velocity = Vector2(0, 0)
        self.rotation = -90
        self.invincible = True
        self.invincible_time = self.invincible_duration

    def draw(self, screen):
        # 无敌时闪烁
        if self.invincible and int(pygame.time.get_ticks() / 100) % 2 == 0:
            return

        rad = math.radians(self.rotation)
        # 飞船顶点（三角形）
        tip = self.position + Vector2(math.cos(rad), math.sin(rad)) * self.radius
        left_back = self.position + Vector2(math.cos(rad + 2.5), math.sin(rad + 2.5)) * self.radius * 0.8
        right_back = self.position + Vector2(math.cos(rad - 2.5), math.sin(rad - 2.5)) * self.radius * 0.8

        # 绘制推进火焰
        if self.thrusting and self.thrust_flame_size > 0:
            flame_length = 15 * self.thrust_flame_size
            flame_tip = self.position - Vector2(math.cos(rad), math.sin(rad)) * (self.radius + flame_length)
            flame_left = self.position - Vector2(math.cos(rad + 0.3), math.sin(rad + 0.3)) * self.radius * 0.5
            flame_right = self.position - Vector2(math.cos(rad - 0.3), math.sin(rad - 0.3)) * self.radius * 0.5
            
            # 半透明火焰
            flame_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.polygon(flame_surface, (*YELLOW, 150), [flame_tip, flame_left, flame_right])
            screen.blit(flame_surface, (0, 0))

        # 绘制飞船
        pygame.draw.polygon(screen, GREEN, [tip, left_back, right_back])
        pygame.draw.polygon(screen, WHITE, [tip, left_back, right_back], 1)

class Asteroid:
    SIZE_LARGE = 30
    SIZE_MEDIUM = 20
    SIZE_SMALL = 10

    def __init__(self, position=None, size=SIZE_LARGE):
        self.size = size
        self.radius = size
        
        if position is None:
            # 随机位置（避免屏幕中心）
            while True:
                x = random.randint(0, SCREEN_WIDTH)
                y = random.randint(0, SCREEN_HEIGHT)
                pos = Vector2(x, y)
                if pos.distance_to(Vector2(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)) > 150:
                    self.position = pos
                    break
        else:
            self.position = Vector2(position)

        # 随机速度
        speed = random.uniform(50, 150) if size == self.SIZE_LARGE else random.uniform(80, 200)
        angle = random.uniform(0, math.pi * 2)
        self.velocity = Vector2(math.cos(angle), math.sin(angle)) * speed

        # 随机旋转
        self.rotation = random.uniform(0, 360)
        self.rotation_speed = random.uniform(-90, 90)  # 度/秒

        # 生成不规则多边形顶点
        self.vertices = self.generate_vertices()

    def generate_vertices(self):
        vertices = []
        num_vertices = random.randint(7, 12)
        for i in range(num_vertices):
            angle = (i / num_vertices) * math.pi * 2
            # 随机偏移半径
            offset = random.uniform(0.7, 1.3) * self.radius
            x = math.cos(angle) * offset
            y = math.sin(angle) * offset
            vertices.append(Vector2(x, y))
        return vertices

    def update(self, dt):
        self.position += self.velocity * dt
        self.rotation += self.rotation_speed * dt

        # 屏幕环绕
        if self.position.x < -self.radius:
            self.position.x = SCREEN_WIDTH + self.radius
        elif self.position.x > SCREEN_WIDTH + self.radius:
            self.position.x = -self.radius
        if self.position.y < -self.radius:
            self.position.y = SCREEN_HEIGHT + self.radius
        elif self.position.y > SCREEN_HEIGHT + self.radius:
            self.position.y = -self.radius

    def split(self):
        if self.size == self.SIZE_SMALL:
            return []
        
        new_size = self.SIZE_MEDIUM if self.size == self.SIZE_LARGE else self.SIZE_SMALL
        asteroids = []
        
        for _ in range(2):
            # 随机偏移位置
            offset_angle = random.uniform(0, math.pi * 2)
            offset_distance = random.uniform(10, 30)
            new_pos = self.position + Vector2(math.cos(offset_angle), math.sin(offset_angle)) * offset_distance
            asteroids.append(Asteroid(new_pos, new_size))
        
        return asteroids

    def get_score(self):
        if self.size == self.SIZE_LARGE:
            return 20
        elif self.size == self.SIZE_MEDIUM:
            return 50
        else:
            return 100

    def draw(self, screen):
        # 转换顶点到世界坐标
        rad = math.radians(self.rotation)
        transformed_vertices = []
        for v in self.vertices:
            # 旋转顶点
            rotated_x = v.x * math.cos(rad) - v.y * math.sin(rad)
            rotated_y = v.x * math.sin(rad) + v.y * math.cos(rad)
            transformed_vertices.append((self.position.x + rotated_x, self.position.y + rotated_y))

        # 绘制小行星
        pygame.draw.polygon(screen, DARK_GRAY, transformed_vertices)
        pygame.draw.polygon(screen, GRAY, transformed_vertices, 2)

class Bullet:
    def __init__(self, position, velocity):
        self.position = Vector2(position)
        self.velocity = Vector2(velocity)
        self.radius = 3
        self.lifetime = 2  # 子弹存活时间（秒）

    def update(self, dt):
        self.position += self.velocity * dt
        self.lifetime -= dt

        # 超出屏幕边界后标记为死亡
        if (self.position.x < -self.radius or self.position.x > SCREEN_WIDTH + self.radius or
            self.position.y < -self.radius or self.position.y > SCREEN_HEIGHT + self.radius):
            self.lifetime = 0

    def is_alive(self):
        return self.lifetime > 0

    def draw(self, screen):
        pygame.draw.circle(screen, YELLOW, (int(self.position.x), int(self.position.y)), self.radius)

class Particle:
    def __init__(self, position, color):
        self.position = Vector2(position)
        self.velocity = Vector2(random.uniform(-150, 150), random.uniform(-150, 150))
        self.color = color
        self.radius = random.randint(2, 4)
        self.lifetime = random.uniform(0.3, 0.8)
        self.max_lifetime = self.lifetime

    def update(self, dt):
        self.position += self.velocity * dt
        self.velocity *= 0.95
        self.lifetime -= dt

    def is_alive(self):
        return self.lifetime > 0

    def draw(self, screen):
        alpha = int(255 * (self.lifetime / self.max_lifetime))
        alpha = max(0, min(255, alpha))  # 确保alpha值在有效范围内
        particle_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        pygame.draw.circle(particle_surface, (*self.color, alpha), 
                         (int(self.position.x), int(self.position.y)), self.radius)
        screen.blit(particle_surface, (0, 0))

class Star:
    def __init__(self):
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = random.randint(0, SCREEN_HEIGHT)
        self.size = random.randint(1, 2)
        self.brightness = random.randint(100, 255)
        self.twinkle_speed = random.uniform(0.5, 2)
        self.twinkle_offset = random.uniform(0, math.pi * 2)

    def draw(self, screen, time):
        brightness = int(self.brightness * (0.5 + 0.5 * math.sin(time * self.twinkle_speed + self.twinkle_offset)))
        brightness = max(50, min(255, brightness))
        pygame.draw.circle(screen, (brightness, brightness, brightness), 
                         (self.x, self.y), self.size)

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Nova Drifter")
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = GameState.MENU
        self.score = 0

        # 创建星空背景
        self.stars = [Star() for _ in range(150)]

        # 初始化字体
        self.title_font = pygame.font.Font(None, 80)
        self.menu_font = pygame.font.Font(None, 40)
        self.score_font = pygame.font.Font(None, 36)

        # 游戏对象
        self.player = None
        self.asteroids = []
        self.bullets = []
        self.particles = []

        self.reset_game()

    def reset_game(self):
        self.player = Player()
        self.asteroids = self.spawn_initial_asteroids()
        self.bullets = []
        self.particles = []
        self.score = 0

    def spawn_initial_asteroids(self):
        asteroids = []
        num_asteroids = random.randint(3, 5)
        for _ in range(num_asteroids):
            asteroid = Asteroid()
            # 简单的不重叠检测
            valid = True
            for other in asteroids:
                if asteroid.position.distance_to(other.position) < asteroid.radius + other.radius + 50:
                    valid = False
                    break
            if valid:
                asteroids.append(asteroid)
        return asteroids

    def create_explosion(self, position, color=WHITE, count=10):
        for _ in range(count):
            self.particles.append(Particle(position, color))

    def check_collisions(self):
        # 子弹与小行星碰撞
        bullets_to_remove = []
        asteroids_to_remove = []
        new_asteroids = []

        for i, bullet in enumerate(self.bullets):
            for j, asteroid in enumerate(self.asteroids):
                if bullet.position.distance_to(asteroid.position) < bullet.radius + asteroid.radius:
                    bullets_to_remove.append(i)
                    asteroids_to_remove.append(j)
                    self.score += asteroid.get_score()
                    self.create_explosion(asteroid.position, YELLOW, 15)
                    # 分裂小行星
                    split_result = asteroid.split()
                    new_asteroids.extend(split_result)
                    break

        # 移除碰撞的对象
        for i in reversed(bullets_to_remove):
            del self.bullets[i]
        for j in reversed(asteroids_to_remove):
            del self.asteroids[j]
        self.asteroids.extend(new_asteroids)

        # 玩家与小行星碰撞
        if not self.player.invincible:
            for asteroid in self.asteroids:
                if self.player.position.distance_to(asteroid.position) < self.player.radius + asteroid.radius:
                    self.player.lives -= 1
                    self.create_explosion(self.player.position, RED, 20)
                    if self.player.lives <= 0:
                        self.state = GameState.GAME_OVER
                    else:
                        self.player.reset()
                    break

    def update(self, dt):
        if self.state != GameState.PLAYING:
            return

        current_time = pygame.time.get_ticks() / 1000
        keys = pygame.key.get_pressed()

        # 更新玩家
        self.player.update(dt, keys)

        # 射击
        if keys[pygame.K_SPACE]:
            bullet = self.player.shoot(current_time)
            if bullet:
                self.bullets.append(bullet)

        # 更新小行星
        for asteroid in self.asteroids:
            asteroid.update(dt)

        # 更新子弹
        self.bullets = [b for b in self.bullets if b.is_alive()]
        for bullet in self.bullets:
            bullet.update(dt)

        # 更新粒子
        self.particles = [p for p in self.particles if p.is_alive()]
        for particle in self.particles:
            particle.update(dt)

        # 碰撞检测
        self.check_collisions()

        # 如果没有小行星了，生成新的一波
        if len(self.asteroids) == 0:
            self.asteroids = self.spawn_initial_asteroids()

    def draw(self):
        self.screen.fill(BLACK)

        # 绘制星空
        current_time = pygame.time.get_ticks() / 1000
        for star in self.stars:
            star.draw(self.screen, current_time)

        if self.state == GameState.MENU:
            self.draw_menu()
        elif self.state == GameState.PLAYING:
            self.draw_game()
        elif self.state == GameState.GAME_OVER:
            self.draw_game_over()

        pygame.display.flip()

    def draw_game(self):
        # 绘制粒子
        for particle in self.particles:
            particle.draw(self.screen)

        # 绘制小行星
        for asteroid in self.asteroids:
            asteroid.draw(self.screen)

        # 绘制子弹
        for bullet in self.bullets:
            bullet.draw(self.screen)

        # 绘制玩家
        self.player.draw(self.screen)

        # 绘制分数
        score_text = self.score_font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_text, (20, 20))

        # 绘制生命
        lives_text = self.score_font.render(f"Lives: {self.player.lives}", True, WHITE)
        self.screen.blit(lives_text, (20, 60))

    def draw_menu(self):
        # 标题
        title_text = self.title_font.render("NOVA DRIFTER", True, GREEN)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3))
        self.screen.blit(title_text, title_rect)

        # 副标题
        subtitle_text = self.menu_font.render("Asteroid Survival Shooter", True, WHITE)
        subtitle_rect = subtitle_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3 + 60))
        self.screen.blit(subtitle_text, subtitle_rect)

        # 开始提示
        start_text = self.menu_font.render("Press any key to start", True, YELLOW)
        start_rect = start_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50))
        self.screen.blit(start_text, start_rect)

        # 控制说明
        controls = [
            "Controls:",
            "LEFT/RIGHT - Rotate",
            "UP - Thrust",
            "SPACE - Shoot"
        ]

        for i, control in enumerate(controls):
            control_text = self.menu_font.render(control, True, GRAY)
            control_rect = control_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 120 + i * 35))
            self.screen.blit(control_text, control_rect)

    def draw_game_over(self):
        # 先绘制游戏画面作为背景
        self.draw_game()

        # 半透明覆盖层
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        # 游戏结束文字
        game_over_text = self.title_font.render("GAME OVER", True, RED)
        game_over_rect = game_over_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3))
        self.screen.blit(game_over_text, game_over_rect)

        # 最终得分
        final_score_text = self.menu_font.render(f"Final Score: {self.score}", True, WHITE)
        final_score_rect = final_score_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(final_score_text, final_score_rect)

        # 重新开始提示
        restart_text = self.menu_font.render("Press R to Restart / Q to Quit", True, YELLOW)
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60))
        self.screen.blit(restart_text, restart_rect)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            if event.type == pygame.KEYDOWN:
                if self.state == GameState.MENU:
                    self.state = GameState.PLAYING
                elif self.state == GameState.GAME_OVER:
                    if event.key == pygame.K_r:
                        self.reset_game()
                        self.state = GameState.PLAYING
                    elif event.key == pygame.K_q:
                        self.running = False

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0  # 转换为秒

            self.handle_events()
            self.update(dt)
            self.draw()

        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()