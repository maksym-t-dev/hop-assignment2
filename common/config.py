"""Константы и параметры задачи размещения деталей в термообрабатывающей печи."""

# Размеры противня (сетчатого поддона), см
TRAY_WIDTH: float = 500.0
TRAY_LENGTH: float = 500.0
TRAY_AREA: float = TRAY_WIDTH * TRAY_LENGTH

# Максимальная грузоподъемность одного противня, кг
MAX_TRAY_WEIGHT: float = 200.0

# Минимальный изоляционный зазор между деталями для предотвращения спекания/деформаций, см
DEFAULT_ISOLATION_GAP: float = 5.0

# Допустимая погрешность для операций с плавающей точкой
FLOAT_TOLERANCE: float = 1e-6

# Константы участников №1 и №2 (обратная совместимость)
TRAY_WIDTH_CM = TRAY_WIDTH
TRAY_LENGTH_CM = TRAY_LENGTH
TRAY_MAX_WEIGHT_KG = MAX_TRAY_WEIGHT
INSULATION_CM = DEFAULT_ISOLATION_GAP                 # з кожного боку деталі, навіть з краю
GAP_BETWEEN_CM = 10.0               # 2 блоки між сусідніми деталями

# Похідні — використовує preprocessor і validator
USABLE_WIDTH_CM = TRAY_WIDTH_CM - 2 * INSULATION_CM      # 490
USABLE_LENGTH_CM = TRAY_LENGTH_CM - 2 * INSULATION_CM    # 490
