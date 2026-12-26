# CAMÕES AI

Consultar README.md e docs/README.md antes de alterar o projeto. Documentação em português europeu e identificadores em inglês. O alvo é o Acer com 4 GB de RAM e Arch Linux. Manter a simulação offline independente de NumPy, scikit-learn e ONNX.

- Instalar com python -m pip install -e . e testar com python -m unittest discover -s tests -v.
- Verificar ruff check src tests training benchmarks.
- Após alterações ao treino ou aos dados, regenerar com python training/notebook.py e verificar o manifesto com python training/verify.py artifacts.
- Manter entradas originais até validar todos os argumentos. Nunca executar previsões, abrir terminais ou contornar as permissões ADEGA.
- Documentar métricas reproduzíveis em docs/evaluation.md e preservar a distinção entre simulação, classificação e validação física.
- Usar commits pequenos em português. Neste projeto, confirmar a identidade Git de imperador1k antes de publicar alterações em seu nome.
