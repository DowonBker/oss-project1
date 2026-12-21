"""게임에 나오는 것들 — Background(배경), Player(플레이어), Bullet(총알), Enemy(적)."""
import os
import random

import pygame

from settings import (
    ASSET_DIR, WIDTH, HEIGHT,
    PLAYER_FRAME, BULLET_FRAME, ENEMY_FRAMES,
    BACKGROUND_IMAGE, CLOUDS_IMAGE, BACKGROUND_SCALE, BACKGROUND_SPEED, CLOUDS_SPEED,
    PLAYER_SPEED, BULLET_SPEED, ENEMY_SPEED_MIN, ENEMY_SPEED_MAX, HUD_HEIGHT,
    FPS, INVINCIBLE_MS, BLINK_MS,
)

_image_cache = {}


def load_frame(name, frame=None, scale=1):
    """assets/ 의 그림 name 에서 frame=(x, y, 가로, 세로) 칸 하나를 잘라 scale로 키운다.

    frame 이 None 이면 그림 전체. 픽셀 그림이라 부드럽게 하지 않고 픽셀 그대로 키운다.
    같은 그림은 한 번만 만들어 두고 다시 쓴다. pygame.display.set_mode() 다음에 불러야 한다.
    """
    key = (name, frame, scale)
    if key not in _image_cache:
        image = pygame.image.load(os.path.join(ASSET_DIR, name)).convert_alpha()
        if frame is not None:
            image = image.subsurface(pygame.Rect(frame))
        w, h = image.get_size()
        _image_cache[key] = pygame.transform.scale(image, (w * scale, h * scale))
    return _image_cache[key]


class Background:
    """아래로 천천히 흐르는 사막 배경 + 조금 더 빨리 흐르는 구름."""

    def __init__(self):
        self.ground = load_frame(BACKGROUND_IMAGE, scale=BACKGROUND_SCALE)
        self.clouds = load_frame(CLOUDS_IMAGE, scale=BACKGROUND_SCALE)
        self.x = (WIDTH - self.ground.get_width()) // 2  # 가운데 맞춤
        self.ground_y = 0
        self.clouds_y = 0

    def update(self):
        self.ground_y = (self.ground_y + BACKGROUND_SPEED) % self.ground.get_height()
        self.clouds_y = (self.clouds_y + CLOUDS_SPEED) % (HEIGHT + self.clouds.get_height())

    def draw(self, screen):
        # 같은 그림을 위아래로 이어 붙여 끊김 없이 반복한다.
        screen.blit(self.ground, (self.x, self.ground_y))
        screen.blit(self.ground, (self.x, self.ground_y - self.ground.get_height()))
        screen.blit(self.clouds, (self.x, self.clouds_y - self.clouds.get_height()))


class Player(pygame.sprite.Sprite):
    """화면 아래쪽에서 좌우로 움직이는 플레이어 비행기."""

    def __init__(self):
        super().__init__()
        self.normal_image = load_frame(*PLAYER_FRAME)
        self.blank_image = pygame.Surface(self.normal_image.get_size(), pygame.SRCALPHA)  # 깜빡일 때 보이는 빈 그림
        self.image = self.normal_image
        self.rect = self.image.get_rect(midbottom=(WIDTH // 2, HEIGHT - 10))
        # 시간 대신 프레임 수로 센다. update() 가 불릴 때만 줄어들어 일시정지 중에는 무적 시간도 흐르지 않는다.
        self.invincible_frames = 0

    @property
    def invincible(self):
        """무적 상태이면 True."""
        return self.invincible_frames > 0

    def start_invincible(self):
        """피격 후 INVINCIBLE_MS 동안 무적 상태가 된다."""
        self.invincible_frames = INVINCIBLE_MS * FPS // 1000

    def update(self, keys):
        """매 프레임 한 번 불린다. keys 는 pygame.key.get_pressed() 의 결과."""
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.rect.x -= PLAYER_SPEED
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.rect.x += PLAYER_SPEED
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.rect.y -= PLAYER_SPEED
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.rect.y += PLAYER_SPEED

        # 플레이어 그림 전체가 화면의 좌우 경계 안에 있도록 제한한다.
        self.rect.left = max(self.rect.left, 0)
        self.rect.right = min(self.rect.right, WIDTH)
        self.rect.top = max(self.rect.top, HUD_HEIGHT)  # HUD 영역 위쪽으로 올라가지 않도록 제한
        self.rect.bottom = min(self.rect.bottom, HEIGHT)

        # 무적 중에는 BLINK_MS 마다 그림과 빈 그림을 번갈아 보여 깜빡이게 한다.
        if self.invincible:
            self.invincible_frames -= 1
            blink_frames = max(1, BLINK_MS * FPS // 1000)
            visible = (self.invincible_frames // blink_frames) % 2 == 0
            self.image = self.normal_image if visible else self.blank_image
        else:
            self.image = self.normal_image

    def shoot(self):
        """플레이어 위쪽 가운데에서 출발하는 총알 하나를 만들어 돌려준다."""
        # TODO(F2): Bullet(x, y) 를 작성할 것.
        #           x 는 플레이어의 가로 가운데, y 는 플레이어의 위쪽 끝이므로 참고.
        return Bullet(self.rect.centerx, self.rect.top)


class Bullet(pygame.sprite.Sprite):
    """플레이어가 쏜 총알. 위로 날아간다."""

    def __init__(self, x, y):
        super().__init__()
        self.image = load_frame(*BULLET_FRAME)
        self.rect = self.image.get_rect(midbottom=(x, y))

    def update(self):
        # TODO(F2): 매 프레임 BULLET_SPEED 만큼 위로 움직이게 할 것.
        #           총알이 화면 위로 완전히 나가면 self.kill() 로 없앨 것.
        self.rect.y -= BULLET_SPEED
        if self.rect.bottom <= 0:
            self.kill()


class Enemy(pygame.sprite.Sprite):
    """화면 위에서 나타나 아래로 내려오는 적. 세 종류 중 하나가 무작위로 나온다."""

    def __init__(self):
        super().__init__()
        self.image = load_frame(*random.choice(ENEMY_FRAMES))
        x = random.randint(0, WIDTH - self.image.get_width())
        self.rect = self.image.get_rect(bottomleft=(x, 0))
        self.speed = random.randint(ENEMY_SPEED_MIN, ENEMY_SPEED_MAX)

    def update(self):
        self.rect.y += self.speed
