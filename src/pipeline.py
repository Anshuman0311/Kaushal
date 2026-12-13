"""Compatibility launcher. The unreviewed legacy cleaner is retired."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.cli import main
if __name__=='__main__':
    if len(sys.argv)>1:
        sys.argv[1]={'inspect':'verify','semantic':'embed'}.get(sys.argv[1],sys.argv[1])
    main()
