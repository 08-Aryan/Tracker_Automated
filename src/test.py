import pickle
with open('logs/files/2025-06-30.bin', 'rb') as f:
    while True:
        try:
            record = pickle.load(f)
            print(record)
        except EOFError:
            break