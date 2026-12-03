"""Freeze or run the registered crossover; report replays its saved JSON registration offline."""
import sys

if __name__ == '__main__':
    if sys.argv[1:] == ['report']:
        from verify import verify
        verify()
    else:
        from registered_probe import main
        main()
