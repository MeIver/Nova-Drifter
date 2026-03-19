"""
Nova Drifter - A 2D Physics-based Space Shooter Game
基于物理的太空射击游戏，包含旋转、惯性、小行星分裂等经典机制
"""

import pygame
import math
import random
from enum import Enum, auto
from typing import List, Tuple, Optional

# 初始化 Pygame
pygame.init()

# 游戏常量
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
FPS = 60

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
DARK_GRAY = (64, 64, 64)
CYAN = (0, 255, 255)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 100, 255)

# 游戏状态枚举
class GameState(Enum):
    MENU = auto()
    PLAYING = auto()
    GAME_OVER = auto()


class GameStateManager:
    """游戏状态管理器"""
    def __init__(self):
        self.state = GameState.MENU
        self.score = 0
        self.lives = 3
        self.font_large = pygame.font.Font(None, 74)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 36)
    
    def reset_game(self):
        """重置游戏状态"""
        self.score = 0
        self.lives = 3
        self.state = GameState.PLAYING
    
    def add_score(self, points: int):
        """增加分数"""
        self.score += points
    
    def lose_life(self) -> bool:
        """失去一条生命，返回是否游戏结束"""
        self.lives -= 1
        if self.lives <= 0:
            self.state = GameState.GAME_OVER
            return True
        return False
    
    def draw_menu(self, screen: pygame.Surface):
        """绘制菜单界面"""
        screen.fill(BLACK)
        
        # 游戏标题
        title = self.font_large.render("NOVA DRIFTER", True, CYAN)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3))
        screen.blit(title, title_rect)
        
        # 副标题
        subtitle = self.font_medium.render("Asteroid Survival Shooter", True, WHITE)
        subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3 + 60))
        screen.blit(subtitle, subtitle_rect)
        
        # 操作说明
        controls = [
            "Controls:",
            "LEFT/RIGHT - Rotate ship",
            "UP - Thrust",
            "SPACE - Fire",
        ]
        y_offset = SCREEN_HEIGHT // 2
        for line in controls:
            text = self.font_small.render(line, True, GRAY)
            text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, y_offset))
            screen.blit(text, text_rect)
            y_offset += 35
        
        # 开始提示
        start_text = self.font_medium.render("Press ANY KEY to Start", True, YELLOW)
        start_rect = start_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT * 2 // 3 + 50))
        screen.blit(start_text, start_rect)
    
    def draw_game_over(self, screen: pygame.Surface):
        """绘制游戏结束界面"""
        # 半透明黑色遮罩
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(180)
        overlay.fill(BLACK)
        screen.blit(overlay, (0, 0))
        
        # 游戏结束标题
        title = self.font_large.render("GAME OVER", True, RED)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3))
        screen.blit(title, title_rect)
        
        # 最终得分
        score_text = self.font_medium.render(f"Final Score: {self.score}", True, WHITE)
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        screen.blit(score_text, score_rect)
        
        # 重新开始提示
        restart_text = self.font_small.render("Press R to Restart", True, GREEN)
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT * 2 // 3))
        screen.blit(restart_text, restart_rect)
        
        # 退出提示
        quit_text = self.font_small.render("Press Q to Quit", True, GRAY)
        quit_rect = quit_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT * 2 // 3 + 50))
        screen.blit(quit_text, quit_rect)
    
    def draw_hud(self, screen: pygame.Surface):
        """绘制游戏 HUD"""
        # 分数显示
        score_text = self.font_medium.render(f"Score: {self.score}", True, WHITE)
        screen.blit(score_text, (20, 20))
        
        # 生命值显示
        lives_text = self.font_medium.render(f"Lives: {self.lives}", True, WHITE)
        screen.blit(lives_text, (20, 65))


class Particle:
    """粒子效果类"""
    def __init__(self, pos: pygame.math.Vector2, velocity: pygame.math.Vector2, 
                 color: Tuple[int, int, int], lifetime: float, size: int = 2):
        self.pos = pygame.math.Vector2(pos)
        self.velocity = pygame.math.Vector2(velocity)
        self.color = color
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = size
        self.alive = True
    
    def update(self, dt: float):
        """更新粒子状态"""
        self.pos += self.velocity * dt
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.alive = False
    
    def draw(self, screen: pygame.Surface):
        """绘制粒子"""
        if not self.alive:
            return
        # 根据剩余生命值计算透明度
        alpha = int(255 * (self.lifetime / self.max_lifetime))
        color_with_alpha = (*self.color, alpha)
        
        # 创建带透明度的表面
        particle_surface = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
        pygame.draw.circle(particle_surface, color_with_alpha, 
                          (self.size, self.size), self.size)
        screen.blit(particle_surface, (int(self.pos.x - self.size), 
                                      int(self.pos.y - self.size)))


class ParticleSystem:
    """粒子系统管理器"""
    def __init__(self):
        self.particles: List[Particle] = []
    
    def spawn_explosion(self, pos: pygame.math.Vector2, count: int = 10, 
                       color: Tuple[int, int, int] = ORANGE, 
                       speed_range: Tuple[float, float] = (50, 150)):
        """生成爆炸效果"""
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(*speed_range)
            velocity = pygame.math.Vector2(math.cos(angle) * speed, 
                                          math.sin(angle) * speed)
            lifetime = random.uniform(0.3, 0.8)
            size = random.randint(2, 4)
            self.particles.append(Particle(pos, velocity, color, lifetime, size))
    
    def spawn_thrust_particles(self, pos: pygame.math.Vector2, direction: float):
        """生成推进器粒子效果"""
        # 在飞船尾部生成粒子
        for _ in range(3):
            angle = direction + math.pi + random.uniform(-0.3, 0.3)
            speed = random.uniform(80, 150)
            velocity = pygame.math.Vector2(math.cos(angle) * speed, 
                                          math.sin(angle) * speed)
            # 添加一些随机偏移
            offset = pygame.math.Vector2(random.uniform(-5, 5), random.uniform(-5, 5))
            particle_pos = pos + offset
            lifetime = random.uniform(0.2, 0.4)
            size = random.randint(3, 5)
            color = random.choice([YELLOW, ORANGE, RED])
            self.particles.append(Particle(particle_pos, velocity, color, lifetime, size))
    
    def update(self, dt: float):
        """更新所有粒子"""
        for particle in self.particles[:]:
            particle.update(dt)
            if not particle.alive:
                self.particles.remove(particle)
    
    def draw(self, screen: pygame.Surface):
        """绘制所有粒子"""
        for particle in self.particles:
            particle.draw(screen)
    
    def clear(self):
        """清除所有粒子"""
        self.particles.clear()


class Bullet:
    """子弹类"""
    def __init__(self, pos: pygame.math.Vector2, direction: float, speed: float = 500):
        self.pos = pygame.math.Vector2(pos)
        self.velocity = pygame.math.Vector2(math.cos(direction) * speed, 
                                            math.sin(direction) * speed)
        self.radius = 3
        self.alive = True
        self.lifetime = 2.0  # 子弹存活时间（秒）
    
    def update(self, dt: float):
        """更新子弹位置"""
        self.pos += self.velocity * dt
        self.lifetime -= dt
        
        # 检查是否超出屏幕或超时
        if (self.pos.x < 0 or self.pos.x > SCREEN_WIDTH or
            self.pos.y < 0 or self.pos.y > SCREEN_HEIGHT or
            self.lifetime <= 0):
            self.alive = False
    
    def draw(self, screen: pygame.Surface):
        """绘制子弹"""
        if not self.alive:
            return
        # 绘制子弹主体
        pygame.draw.circle(screen, YELLOW, (int(self.pos.x), int(self.pos.y)), self.radius)
        # 绘制子弹尾部（运动轨迹效果）
        tail_pos = self.pos - self.velocity.normalize() * 8
        pygame.draw.line(screen, ORANGE, (int(self.pos.x), int(self.pos.y)), 
                        (int(tail_pos.x), int(tail_pos.y)), 2)


class Asteroid:
    """小行星类"""
    # 尺寸定义: (半径, 分数, 顶点数)
    SIZES = {
        'large': (30, 20, 8),
        'medium': (20, 50, 6),
        'small': (10, 100, 5)
    }
    
    def __init__(self, pos: pygame.math.Vector2, size_type: str, 
                 velocity: Optional[pygame.math.Vector2] = None):
        self.pos = pygame.math.Vector2(pos)
        self.size_type = size_type
        self.radius, self.score, vertex_count = self.SIZES[size_type]
        
        # 随机速度
        if velocity is None:
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(30, 80)
            self.velocity = pygame.math.Vector2(math.cos(angle) * speed, 
                                                math.sin(angle) * speed)
        else:
            self.velocity = pygame.math.Vector2(velocity)
        
        # 旋转速度
        self.rotation = 0
        self.rotation_speed = random.uniform(-30, 30)  # 度/秒
        
        # 生成不规则形状
        self.vertices = self._generate_vertices(vertex_count)
        
        self.alive = True
    
    def _generate_vertices(self, count: int) -> List[pygame.math.Vector2]:
        """生成不规则多边形顶点"""
        vertices = []
        for i in range(count):
            angle = (i / count) * 2 * math.pi
            # 随机偏移半径，创造不规则形状
            offset = random.uniform(0.7, 1.3)
            x = math.cos(angle) * self.radius * offset
            y = math.sin(angle) * self.radius * offset
            vertices.append(pygame.math.Vector2(x, y))
        return vertices
    
    def update(self, dt: float):
        """更新小行星状态"""
        self.pos += self.velocity * dt
        self.rotation += self.rotation_speed * dt
        
        # 屏幕环绕
        if self.pos.x < -self.radius:
            self.pos.x = SCREEN_WIDTH + self.radius
        elif self.pos.x > SCREEN_WIDTH + self.radius:
            self.pos.x = -self.radius
        
        if self.pos.y < -self.radius:
            self.pos.y = SCREEN_HEIGHT + self.radius
        elif self.pos.y > SCREEN_HEIGHT + self.radius:
            self.pos.y = -self.radius
    
    def draw(self, screen: pygame.Surface):
        """绘制小行星"""
        # 计算旋转后的顶点
        rotated_vertices = []
        for vertex in self.vertices:
            # 旋转
            cos_r = math.cos(math.radians(self.rotation))
            sin_r = math.sin(math.radians(self.rotation))
            rx = vertex.x * cos_r - vertex.y * sin_r
            ry = vertex.x * sin_r + vertex.y * cos_r
            # 平移到位置
            rotated_vertices.append((self.pos.x + rx, self.pos.y + ry))
        
        # 根据大小选择颜色
        if self.size_type == 'large':
            color = DARK_GRAY
            edge_color = GRAY
        elif self.size_type == 'medium':
            color = GRAY
            edge_color = WHITE
        else:
            color = WHITE
            edge_color = CYAN
        
        # 绘制填充多边形
        pygame.draw.polygon(screen, color, rotated_vertices)
        # 绘制边缘高光
        pygame.draw.polygon(screen, edge_color, rotated_vertices, 2)
    
    def split(self) -> List['Asteroid']:
        """分裂成小行星"""
        children = []
        if self.size_type == 'large':
            new_size = 'medium'
        elif self.size_type == 'medium':
            new_size = 'small'
        else:
            return children  # 小行星不分裂
        
        # 生成两个较小的行星
        for _ in range(2):
            # 随机方向偏移
            angle_offset = random.uniform(-0.5, 0.5)
            speed_multiplier = random.uniform(1.2, 1.5)
            new_velocity = self.velocity.rotate(math.degrees(angle_offset)) * speed_multiplier
            children.append(Asteroid(self.pos, new_size, new_velocity))
        
        return children
    
    def get_circle_collision(self) -> Tuple[pygame.math.Vector2, float]:
        """获取圆形碰撞检测参数"""
        return self.pos, self.radius


class Player:
    """玩家飞船类"""
    def __init__(self):
        self.pos = pygame.math.Vector2(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.velocity = pygame.math.Vector2(0, 0)
        self.direction = -math.pi / 2  # 朝向上方
        self.radius = 15
        
        # 物理参数
        self.thrust_power = 300  # 推进力
        self.max_speed = 400
        self.rotation_speed = 180  # 度/秒
        self.friction = 0.99  # 摩擦力（惯性衰减）
        
        # 射击冷却
        self.shoot_cooldown = 0.3
        self.shoot_timer = 0
        
        # 无敌状态
        self.invincible = False
        self.invincible_time = 2.0
        self.invincible_timer = 0
        self.blink_timer = 0
        self.visible = True
        
        # 推进状态
        self.thrusting = False
        
        self.alive = True
    
    def reset(self):
        """重置玩家状态"""
        self.pos = pygame.math.Vector2(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.velocity = pygame.math.Vector2(0, 0)
        self.direction = -math.pi / 2
        self.invincible = True
        self.invincible_timer = self.invincible_time
        self.shoot_timer = 0
    
    def update(self, dt: float, keys: dict, particle_system: ParticleSystem):
        """更新玩家状态"""
        self.thrusting = False
        
        # 旋转控制
        if keys[pygame.K_LEFT]:
            self.direction -= math.radians(self.rotation_speed) * dt
        if keys[pygame.K_RIGHT]:
            self.direction += math.radians(self.rotation_speed) * dt
        
        # 推进控制
        if keys[pygame.K_UP]:
            self.thrusting = True
            thrust = pygame.math.Vector2(math.cos(self.direction) * self.thrust_power,
                                        math.sin(self.direction) * self.thrust_power)
            self.velocity += thrust * dt
            
            # 生成推进粒子
            if random.random() < 0.7:
                particle_system.spawn_thrust_particles(self.pos, self.direction)
        
        # 应用摩擦力
        self.velocity *= self.friction
        
        # 限制最大速度
        if self.velocity.length() > self.max_speed:
            self.velocity = self.velocity.normalize() * self.max_speed
        
        # 更新位置
        self.pos += self.velocity * dt
        
        # 限制在屏幕内
        self.pos.x = max(self.radius, min(SCREEN_WIDTH - self.radius, self.pos.x))
        self.pos.y = max(self.radius, min(SCREEN_HEIGHT - self.radius, self.pos.y))
        
        # 更新射击冷却
        if self.shoot_timer > 0:
            self.shoot_timer -= dt
        
        # 更新无敌状态
        if self.invincible:
            self.invincible_timer -= dt
            self.blink_timer -= dt
            if self.blink_timer <= 0:
                self.visible = not self.visible
                self.blink_timer = 0.1
            if self.invincible_timer <= 0:
                self.invincible = False
                self.visible = True
    
    def shoot(self) -> Optional[Bullet]:
        """发射子弹"""
        if self.shoot_timer <= 0:
            self.shoot_timer = self.shoot_cooldown
            # 在飞船前方生成子弹
            offset = pygame.math.Vector2(math.cos(self.direction) * 20,
                                        math.sin(self.direction) * 20)
            bullet_pos = self.pos + offset
            return Bullet(bullet_pos, self.direction)
        return None
    
    def draw(self, screen: pygame.Surface):
        """绘制飞船"""
        if not self.visible:
            return
        
        # 计算飞船顶点（三角形）
        front = pygame.math.Vector2(math.cos(self.direction) * 20,
                                   math.sin(self.direction) * 20)
        left = pygame.math.Vector2(math.cos(self.direction + 2.5) * 15,
                                  math.sin(self.direction + 2.5) * 15)
        right = pygame.math.Vector2(math.cos(self.direction - 2.5) * 15,
                                   math.sin(self.direction - 2.5) * 15)
        
        points = [
            (self.pos.x + front.x, self.pos.y + front.y),
            (self.pos.x + left.x, self.pos.y + left.y),
            (self.pos.x + right.x, self.pos.y + right.y)
        ]
        
        # 绘制飞船主体
        ship_color = CYAN if not self.invincible else WHITE
        pygame.draw.polygon(screen, ship_color, points)
        pygame.draw.polygon(screen, WHITE, points, 2)
        
        # 绘制推进器火焰
        if self.thrusting:
            # 火焰顶点
            flame_back = pygame.math.Vector2(math.cos(self.direction + math.pi) * 25,
                                            math.sin(self.direction + math.pi) * 25)
            flame_left = pygame.math.Vector2(math.cos(self.direction + 2.2) * 10,
                                            math.sin(self.direction + 2.2) * 10)
            flame_right = pygame.math.Vector2(math.cos(self.direction - 2.2) * 10,
                                             math.sin(self.direction - 2.2) * 10)
            
            flame_points = [
                (self.pos.x + flame_back.x, self.pos.y + flame_back.y),
                (self.pos.x + flame_left.x, self.pos.y + flame_left.y),
                (self.pos.x + flame_right.x, self.pos.y + flame_right.y)
            ]
            
            # 半透明火焰效果
            flame_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.polygon(flame_surface, (255, 200, 0, 180), flame_points)
            screen.blit(flame_surface, (0, 0))
            
            # 内部亮黄色火焰
            inner_flame_back = pygame.math.Vector2(math.cos(self.direction + math.pi) * 18,
                                                  math.sin(self.direction + math.pi) * 18)
            inner_flame_left = pygame.math.Vector2(math.cos(self.direction + 2.4) * 6,
                                                  math.sin(self.direction + 2.4) * 6)
            inner_flame_right = pygame.math.Vector2(math.cos(self.direction - 2.4) * 6,
                                                   math.sin(self.direction - 2.4) * 6)
            
            inner_flame_points = [
                (self.pos.x + inner_flame_back.x, self.pos.y + inner_flame_back.y),
                (self.pos.x + inner_flame_left.x, self.pos.y + inner_flame_left.y),
                (self.pos.x + inner_flame_right.x, self.pos.y + inner_flame_right.y)
            ]
            pygame.draw.polygon(screen, YELLOW, inner_flame_points)
    
    def get_circle_collision(self) -> Tuple[pygame.math.Vector2, float]:
        """获取圆形碰撞检测参数"""
        return self.pos, self.radius


class StarField:
    """星空背景类"""
    def __init__(self, star_count: int = 150):
        self.stars = []
        for _ in range(star_count):
            self.stars.append({
                'pos': (random.randint(0, SCREEN_WIDTH), random.randint(0, SCREEN_HEIGHT)),
                'size': random.choice([1, 1, 1, 2, 2, 3]),
                'brightness': random.uniform(0.3, 1.0),
                'twinkle_speed': random.uniform(1, 3)
            })
    
    def draw(self, screen: pygame.Surface, dt: float):
        """绘制星空"""
        for star in self.stars:
            # 闪烁效果
            star['brightness'] += star['twinkle_speed'] * dt
            brightness = abs(math.sin(star['brightness']))
            
            # 计算颜色
            intensity = int(100 + 155 * brightness)
            color = (intensity, intensity, intensity)
            
            # 绘制星星
            pygame.draw.circle(screen, color, star['pos'], star['size'])


class Game:
    """游戏主类"""
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Nova Drifter - Asteroid Survival Shooter")
        self.clock = pygame.time.Clock()
        self.running = True
        
        # 初始化游戏组件
        self.state_manager = GameStateManager()
        self.particle_system = ParticleSystem()
        self.star_field = StarField()
        
        # 游戏对象
        self.player: Optional[Player] = None
        self.bullets: List[Bullet] = []
        self.asteroids: List[Asteroid] = []
        
        # 生成初始小行星
        self._spawn_initial_asteroids()
    
    def _spawn_initial_asteroids(self):
        """生成初始小行星"""
        self.asteroids.clear()
        count = random.randint(3, 5)
        
        for _ in range(count):
            # 确保不生成在玩家附近
            while True:
                pos = pygame.math.Vector2(
                    random.randint(50, SCREEN_WIDTH - 50),
                    random.randint(50, SCREEN_HEIGHT - 50)
                )
                center = pygame.math.Vector2(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
                if pos.distance_to(center) > 150:
                    break
            
            self.asteroids.append(Asteroid(pos, 'large'))
    
    def _check_collisions(self):
        """检查碰撞"""
        # 子弹与小行星碰撞
        for bullet in self.bullets[:]:
            for asteroid in self.asteroids[:]:
                if self._circle_collision(bullet.pos, bullet.radius,
                                         asteroid.pos, asteroid.radius):
                    # 子弹击中小行星
                    bullet.alive = False
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    
                    # 增加分数
                    self.state_manager.add_score(asteroid.score)
                    
                    # 生成爆炸粒子
                    self.particle_system.spawn_explosion(
                        asteroid.pos, count=15, 
                        color=GRAY if asteroid.size_type == 'large' else WHITE,
                        speed_range=(80, 200)
                    )
                    
                    # 分裂小行星
                    children = asteroid.split()
                    self.asteroids.extend(children)
                    
                    # 移除被击中的小行星
                    if asteroid in self.asteroids:
                        self.asteroids.remove(asteroid)
                    
                    break
        
        # 玩家与小行星碰撞
        if self.player and not self.player.invincible:
            player_pos, player_radius = self.player.get_circle_collision()
            for asteroid in self.asteroids:
                if self._circle_collision(player_pos, player_radius,
                                         asteroid.pos, asteroid.radius):
                    # 碰撞发生
                    self._handle_player_collision()
                    break
    
    def _circle_collision(self, pos1: pygame.math.Vector2, r1: float,
                         pos2: pygame.math.Vector2, r2: float) -> bool:
        """圆形碰撞检测"""
        distance = pos1.distance_to(pos2)
        return distance < (r1 + r2)
    
    def _handle_player_collision(self):
        """处理玩家碰撞"""
        # 生成爆炸粒子
        self.particle_system.spawn_explosion(
            self.player.pos, count=20, color=CYAN, speed_range=(100, 250)
        )
        
        # 失去生命
        game_over = self.state_manager.lose_life()
        
        if not game_over:
            # 重置玩家位置
            self.player.reset()
    
    def _reset_game(self):
        """重置游戏"""
        self.state_manager.reset_game()
        self.player = Player()
        self.bullets.clear()
        self.particle_system.clear()
        self._spawn_initial_asteroids()
    
    def run(self):
        """主游戏循环"""
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0  # 转换为秒
            
            # 事件处理
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                
                elif event.type == pygame.KEYDOWN:
                    if self.state_manager.state == GameState.MENU:
                        self._reset_game()
                    
                    elif self.state_manager.state == GameState.GAME_OVER:
                        if event.key == pygame.K_r:
                            self._reset_game()
                        elif event.key == pygame.K_q:
                            self.running = False
                    
                    elif self.state_manager.state == GameState.PLAYING:
                        if event.key == pygame.K_SPACE:
                            bullet = self.player.shoot()
                            if bullet:
                                self.bullets.append(bullet)
            
            # 更新和渲染
            if self.state_manager.state == GameState.MENU:
                self.star_field.draw(self.screen, dt)
                self.state_manager.draw_menu(self.screen)
            
            elif self.state_manager.state == GameState.PLAYING:
                self._update_game(dt)
                self._draw_game()
            
            elif self.state_manager.state == GameState.GAME_OVER:
                self._draw_game()
                self.state_manager.draw_game_over(self.screen)
            
            pygame.display.flip()
        
        pygame.quit()
    
    def _update_game(self, dt: float):
        """更新游戏逻辑"""
        keys = pygame.key.get_pressed()
        
        # 更新玩家
        self.player.update(dt, keys, self.particle_system)
        
        # 更新子弹
        for bullet in self.bullets[:]:
            bullet.update(dt)
            if not bullet.alive:
                self.bullets.remove(bullet)
        
        # 更新小行星
        for asteroid in self.asteroids:
            asteroid.update(dt)
        
        # 更新粒子
        self.particle_system.update(dt)
        
        # 检查碰撞
        self._check_collisions()
        
        # 检查是否所有小行星都被消灭
        if len(self.asteroids) == 0:
            self._spawn_initial_asteroids()
    
    def _draw_game(self):
        """绘制游戏画面"""
        # 清空屏幕
        self.screen.fill(BLACK)
        
        # 绘制星空背景
        self.star_field.draw(self.screen, 0)
        
        # 绘制小行星
        for asteroid in self.asteroids:
            asteroid.draw(self.screen)
        
        # 绘制子弹
        for bullet in self.bullets:
            bullet.draw(self.screen)
        
        # 绘制玩家
        self.player.draw(self.screen)
        
        # 绘制粒子
        self.particle_system.draw(self.screen)
        
        # 绘制 HUD
        self.state_manager.draw_hud(self.screen)


def main():
    """主函数"""
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
