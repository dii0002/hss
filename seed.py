from app.database.seed_data import seed
if __name__=='__main__':print('Бастапқы деректер енгізілді.' if seed() else 'Бар деректер сақталды.')
