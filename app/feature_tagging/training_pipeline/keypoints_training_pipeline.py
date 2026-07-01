import json
import os

import numpy as np
import pandas as pd
from tqdm import tqdm
from sklearn.preprocessing import LabelEncoder
import configparser
from pickle import dump, load

import warnings
warnings.filterwarnings('ignore')
from datetime import datetime
from sklearn.model_selection import RandomizedSearchCV, GridSearchCV
from sklearn.metrics import roc_auc_score, make_scorer, accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from sklearn.model_selection import StratifiedKFold
from xgboost import XGBClassifier
import multiprocessing as mp
from sklearn.model_selection import train_test_split
import joblib

pft_config = configparser.ConfigParser()
pft_config.read('configs/CONFIG.INI')

classes_id_names ={'short sleeve top':1,
'long sleeve top':2,
'short sleeve outwear':3,
'long sleeve outwear':4,
'vest':5,
'sling':6,
'shorts':7,
'trousers':8,
'skirt':9,
'short sleeve dress':10,
'long sleeve dress':11,
'vest dress':12,
'sling dress':13}

gt_class_keypoints_dict = {1: (0, 25), 2: (25, 58), 3: (58, 89),
            4: (89, 128), 5: (128, 143), 6: (143, 158), 7: (158, 168),
            8: (168, 182), 9: (182, 190), 10: (190, 219),
            11: (219, 256), 12: (256, 275), 13: (275, 294)}

""" load label encoding model """
labelencoder_path = pft_config.get('keypoints_training_pipeline', 'labelencoder_path')
labelencoder = load(open(labelencoder_path, 'rb'))

""" All display names features """
all_display_name = ["Sleeves", "Neckline", "Length", "Silhouette/style",
                    "Sleeves", "Length",  "Style",
                    "Fit/style","Length", "Waist","Cut/style",
                    "Fit/style","Length", "Waist","Cut/style",
                    "Style","Length",
                    "Neckline","Sleeves","Length",
                    "sleeves","Length",
                    "Neckline", "Sleeves", "Length", "Style", "Fit",
                    "Length/style","pattern/style",
                    "Length", "Style",
                    "Neckline","Sleeves","Length",
                    "Neckline","Sleeves","Length",
                    "Length"]
all_display_name = [item.strip() for item in all_display_name]

""" xgboost params """

xgb_learning_rate = float(pft_config.get('keypoints_training_pipeline', 'xgb_learning_rate'))
xgb_n_estimators = int(pft_config.get('keypoints_training_pipeline', 'xgb_n_estimators'))
xgb_objective = pft_config.get('keypoints_training_pipeline', 'xgb_objective')

""" annotation files paths """
dress_ann_datumaro_path = pft_config.get('keypoints_training_pipeline', 'dress_ann_datumaro_path')
dress_keypoints_path = pft_config.get('keypoints_training_pipeline', 'dress_keypoints_path')

""" xgboost """
gpu_id = pft_config.get('keypoints_training_pipeline', 'gpu_id')

def read_keypoints_and_annotations():

    # Reading annotation file
    f = open (dress_ann_datumaro_path, "r")
    ann_data = json.loads(f.read())

    # Reading keypoints file
    f = open (dress_keypoints_path, "r")
    keypoints_json = json.loads(f.read())

    features_headers = list(ann_data['items'][0]['annotations'][0]['attributes'].keys())
    features_headers = ['Image_names', 'Labels'] + features_headers

    features_df = pd.DataFrame(columns=features_headers)

    image_names = []
    labels = []
    all_attributes = []

    i = 0
    for item in tqdm(ann_data['items']):

        image_name = item['image']['path']
        label_id = item['annotations'][0]['label_id']
        label = ann_data['categories']['label']['labels'][label_id]['name']
        attributes = list(item['annotations'][0]['attributes'].values())

        image_names.append(image_name)
        labels.append(label)
        all_attributes.append(attributes)

        row = [image_name, label] + attributes

        features_df.loc[i] = row
        i = i + 1

        # if (i == 1000):
        #     break

    """ Dress Keypoints """

    image_names = keypoints_json.keys()
    garment_class = []
    keypoints = []

    for image_name in image_names:

        image_json = keypoints_json[image_name]
        garment_class.append(image_json['class'])
        keypoints.append(image_json['keypoints'])
        # keypoints['confidence']

    keypoints_df = pd.DataFrame()

    # append columns to an empty DataFrame
    keypoints_df['Image_names'] = image_names
    keypoints_df['garment_class'] = garment_class
    keypoints_df['keypoints'] = keypoints

    for i in tqdm(range(len(keypoints_df))):

        garment_class = keypoints_df['garment_class'].iloc[i]
        garment_class_id = classes_id_names[garment_class]
        start,end = gt_class_keypoints_dict[garment_class_id]

        start_lst = np.zeros((start,2), dtype=int).tolist()
        end_lst = np.zeros((294-end,2), dtype=int).tolist()

        keypoints_lst = keypoints_df['keypoints'].iloc[i]
        keypoints_lst = start_lst+keypoints_lst+end_lst

        arr = np.array(keypoints_lst)
        keypoints_lst = list(arr.reshape(-1,))

        keypoints_df['keypoints'].iloc[i] = keypoints_lst

    features_keypoints_df = pd.merge(features_df, keypoints_df, on="Image_names")
    features_keypoints_df.fillna('None', inplace=True)

    return features_keypoints_df


""" lists of lists to numpy ndarray """

def list_of_list_to_ndarray(nested_list):

  for i in range(len(nested_list)):
    nested_list[i] = list(nested_list[i])
  nested_list = list(nested_list)
  return nested_list


def timer(start_time=None):
    if not start_time:
        start_time = datetime.now()
        return start_time
    elif start_time:
        thour, temp_sec = divmod((datetime.now() - start_time).total_seconds(), 3600)
        tmin, tsec = divmod(temp_sec, 60)
        print('\n Time taken: %i hours %i minutes and %s seconds.' % (thour, tmin, round(tsec, 2)))


def evaluate(trained_model, xgboost_classifier_name, path, x_test, y_test):

  xgboost_classifier_name = xgboost_classifier_name.replace('/','_')

  joblib.dump(trained_model, path+xgboost_classifier_name+'.pkl') # save model

  # classes = labelencoder.transform(trained_model.classes_)

  # evaluate trained model on test data
  ypred = trained_model.predict(x_test)
  # evaluate predictions
  accuracy = accuracy_score(y_test, ypred)
  # calculate F1 score
  f1score_micro = f1_score(y_test, ypred, average='micro')
  f1score_macro = f1_score(y_test, ypred, average='macro')
  f1score_weighted = f1_score(y_test, ypred, average='weighted')
  # confusion matrix
  confusionmatrix = confusion_matrix(y_test, ypred)

  print("label model Accuracy: %.2f%%" % (accuracy * 100.0))
  print("label model f1 score: %.2f%%" % (f1score_micro * 100.0))
  print("label model f1 score: %.2f%%" % (f1score_macro * 100.0))
  print("label model f1 score: %.2f%%" % (f1score_weighted * 100.0))
  print("label model confusion matrix")
  print (trained_model.classes_)
  print (confusionmatrix)


def xgb_train(train_x, train_label, test_x, test_label, name, learning_rate=0.1, n_estimators=140, max_depth=15,
            min_child_weight=30, gamma=15, subsample=1.0, colsample_bytree=0.8,
            objective='multi:softmax', nthread=8, seed=27):

    xgbClassifier = XGBClassifier(learning_rate=learning_rate, n_estimators=n_estimators, max_depth=max_depth, 
                                  min_child_weight=min_child_weight, gamma=gamma, subsample=subsample, 
                                  colsample_bytree=colsample_bytree, objective=objective, 
                                  nthread=nthread, seed=seed, tree_method='gpu_hist', gpu_id=gpu_id)
    
    xgbClassifier.fit(train_x, train_label, eval_set=[(train_x, train_label), (test_x, test_label)])#, sample_weight=classes_weights)
    return xgbClassifier


def xgb_grid_search(train_x, train_label, test_x, test_label, name, nthread, out_path):
    folds = 3
    param_comb = 5

    params = {
        'min_child_weight': [3, 6, 9],
        'gamma': [ 1, 3, 5],
        'subsample': [ 0.6, 0.8, 1.0],
        'colsample_bytree': [0.6, 0.8, 1.0],
        'max_depth': [3, 6, 9]
        }
    
    xgb = XGBClassifier(learning_rate=0.01, n_estimators=140, objective='multi:softmax',
                        nthread=nthread, tree_method='gpu_hist', gpu_id=gpu_id)

    scoring = {
        'accuracy': make_scorer(accuracy_score),
               'precision': make_scorer(precision_score, average = 'macro'),
               'recall': make_scorer(recall_score, average = 'macro'),
               'f1_macro': make_scorer(f1_score, average = 'macro'),
               'f1_weighted': make_scorer(f1_score, average = 'weighted')
              }

    skf = StratifiedKFold(n_splits=folds, shuffle = True, random_state = 1001)
    random_search = RandomizedSearchCV(xgb, param_distributions=params, n_iter=param_comb, 
                                       scoring='balanced_accuracy', n_jobs=4, cv=skf.split(train_x,train_label),
                                       verbose=2, random_state=1001 )
    # Here we go
    start_time = timer(None) # timing starts from this point for "start_time" variable
    random_search.fit(train_x, train_label)#, sample_weight=classes_weights)
    timer(start_time) # timing ends here for "start_time" variable
    
    print('\n All results:')
    print(random_search.cv_results_)
    print('\n Best estimator:')
    print(random_search.best_estimator_)
    print('\n Best normalized gini score for %d-fold search with %d parameter combinations:' % (folds, param_comb))
    print(random_search.best_score_ * 2 - 1)
    print('\n Best hyperparameters:')
    print(random_search.best_params_)

    colsample_bytree = random_search.best_estimator_.colsample_bytree
    gamma = random_search.best_estimator_.gamma
    max_depth = random_search.best_estimator_.max_depth
    min_child_weight = random_search.best_estimator_.min_child_weight
    subsample = random_search.best_estimator_.subsample

    trained_model = xgb_train(train_x, train_label, test_x, test_label, name, learning_rate=xgb_learning_rate, n_estimators=xgb_n_estimators, max_depth=max_depth,
            min_child_weight=min_child_weight, gamma=gamma, subsample=subsample, colsample_bytree=colsample_bytree,
            objective=xgb_objective, nthread=nthread, seed=27)

    evaluate(trained_model, name, out_path, test_x, test_label)
    

def run():
    #####

    save_model_path = pft_config.get('keypoints_training_pipeline', 'save_model_path')

    os.makedirs(save_model_path, exist_ok = True)

    nthread = int(pft_config.get('keypoints_training_pipeline', 'nthread'))

    processes = []

    features_keypoints_df = read_keypoints_and_annotations()

    columns = features_keypoints_df.columns
    for col in columns:
        col = col.strip()
        if col in all_display_name:
            feature_df = features_keypoints_df[[col,'keypoints']]
            feature_df = feature_df.dropna()
            feature_df = feature_df[feature_df[col] != 'None']
            
            print ('####################################')

            train_x = feature_df['keypoints'].values
            train_x = list_of_list_to_ndarray(train_x)
            train_x = np.array(train_x)

            train_label = feature_df[col].values
            train_label = np.array(train_x)
            train_label = feature_df[col].values
            train_label = labelencoder.transform(train_label)
            train_label = train_label.reshape(-1,1)

            train_x, test_x, train_label, test_label = train_test_split(train_x, train_label, test_size=0.25, random_state=42)

            xgb_grid_search(train_x, train_label, test_x, test_label, col, nthread, save_model_path)
    #         process = mp.Process(target=xgb_grid_search,
    #                              args=(train_x, train_label, test_x, test_label, col, nthread, save_model_path,))
    #         process.start()
    #         processes.append(process)
    #
    # for process in processes:
    #     process.join()
