TRAY_WIDTH_CM = 500.0
TRAY_LENGTH_CM = 500.0
TRAY_MAX_WEIGHT_KG = 200.0
INSULATION_CM = 5.0                 # з кожного боку деталі, навіть з краю
GAP_BETWEEN_CM = 10.0               # 2 блоки між сусідніми деталями

# Похідні — використовує preprocessor і validator
USABLE_WIDTH_CM = TRAY_WIDTH_CM - 2 * INSULATION_CM      # 490
USABLE_LENGTH_CM = TRAY_LENGTH_CM - 2 * INSULATION_CM    # 490
