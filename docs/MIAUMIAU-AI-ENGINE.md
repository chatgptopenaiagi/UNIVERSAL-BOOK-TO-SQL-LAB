# MIAUMIAU — Universal AI Integration Engine

The library separates provider communication from application authority. The Python package `miaumiau_ai` contains the stdio transport, runtime management, permission controller and typed application tool descriptors. It imports no Book Lab, Tk, database-driver, CUDA or document-processing modules. Its core uses the Python standard library.

Book Lab registers its own tools in `booklab.ai`. A second application can supply a different registry, rendering layer and user-controlled data root. The adapter remains an optional upstream dependency with a version lock. The reusable SDK can be built separately and installed without installing Book Lab.

[Public API](ENGINE-API.md) · [Integration example](ENGINE-INTEGRATION-GUIDE.md) · [Provider development](ENGINE-PROVIDER-DEVELOPMENT.md) · [Compatibility](ENGINE-COMPATIBILITY.md)
