# pft-fashion-clothing
This repo contains women fashion wears it contains scrapper, model pipeline and endpoints. 

## Product Feature Tagging

## What is it?
A recommender system where we can recommend similar types of dresses to the user.

* `/dress_keypoints`: A segmentation model returns the type of dress and its features.
* `/recommend_dresses`: given a type of dress, it returns similar dresses.

## Project structure

The directory structure of Product Feature Tagging is as follows:

```
├── README.md               <- The top-level README for developers using this project
├── app                     <- Source code for the API
│   ├── configs             <- Configuration files for tests and constants
│   ├── featue_tagging      <- Keypoints models and scraper code
│   ├── routes              <- Source code for each endpoint
└── requirements.txt        <- The requirements file for reproducing the production environment
```

> Note: Application code is grouped such that files related to the same topic are localized, and not such that code that is functionally similar is localized.

## Getting started
To get the project running locally first create and spin up a conda environment as follows:

```bash
conda create python=3.8 --name pft -y && conda activate pft
```

Next from project's root folder install the required dependencies:

For Linux:
```bash
pip install -r requirements.txt
```

Next go into app folder and run following command to run the live server:

```bash
uvicorn launch_api:app --reload
```