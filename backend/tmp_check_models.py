import sys, os, importlib.util
sys.path.append('backend')
spec = importlib.util.spec_from_file_location('models', r'C:/Users/sgshr/Downloads/Adrian/Upwork Proposal Writer/backend/app/models.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
print('SuitabilityEvaluation fields:', list(mod.SuitabilityEvaluation.__fields__.keys()))
