
gt_class_keypoints_dict = {1: (0, 25), 2: (25, 58), 3: (58, 89),
                           4: (89, 128), 5: (128, 143), 6: (143, 158), 7: (158, 168),
                           8: (168, 182), 9: (182, 190), 10: (190, 219),
                           11: (219, 256), 12: (256, 275), 13: (275, 294)}

short_sleeves_top = { 'neck': (0, 6), 'right_sleeves': (6, 12),
                      'left_sleeves':(19, 25), 'front': (11, 20)}

long_sleeves_top = { 'neck': (0, 6), 'right_sleeves': (6, 16),
                      'left_sleeves':(23, 33), 'front': (15, 24)}

short_sleeves_outwear = { 'neck': (0, 6), 'right_sleeves': (6, 12),
                      'left_sleeves':(19, 25), 'front': (11, 20)}

long_sleeves_outwear = { 'neck': (0, 6), 'right_sleeves': (6, 16),
                      'left_sleeves':(23, 33), 'front': (15, 24)}

vest = { 'neck': (0, 6), 'front': (6, 15)}

sling = { 'neck': (0, 6), 'front': (6, 15)}

shorts = { 'style': (0, 10)}

trousers = { 'style': (0, 10)} #

skirt = { 'style': (0, 8)}

short_sleeve_dress =  {'neck': (0, 6), 'right_sleeves': (6, 12),
                      'left_sleeves': (23, 29), 'front': (11, 24)}

long_sleeve_dress = {'neck': (0, 6), 'right_sleeves': (6, 16),
                      'left_sleeves': (27, 37), 'front': (15, 28)}

vest_dress = {'neck': (0, 6), 'front': (6, 19)}

sling_dress = {'neck': (0, 6), 'front': (6, 19)}

dress = ['Silhouette/style', 'Color']
jackets = ['pockets ', 'color', 'style']
trousers = ['pockets', 'style', 'color', 'waist']
jeans = ['pockets', 'style', 'color', 'waist']
coats = ['color', 'collar', 'pockets']
Jumpers_cardigans = ['color']
Jumpsuits_playsuits = ['collar', 'Silhouette', 'color']
Shirts_tunics = ['Style', 'color']
shorts = ['style', 'color']
skirts = ['style', 'color']
Sweatshirts = ['hooded', 'color']
T_shirts = ['color']
Dungarees = ['color']
