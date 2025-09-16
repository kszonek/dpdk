# CodiAI Code Assistance PoC

## Description
This preview uses local llama model to:
1. index a repo
2. allow asking questions about the code base

Local model runs on CPU (as my ancient GPU is not supported byu any modern version of CUDA)

## Installation
Installing dependencies can be done with simple script `./codi_ai/install.sh`

Script sets up venv, installs required python dependencies, installs ollama (with snap on ubuntu and with brew on macos).

## Usage


First step is to index repo - this can take some time.
```
python3 codi_ai/index.py
```

Then start chat:
```
python3 codi_ai/chat.py
```

Qurstions can be asked with stdin, after prompt `>` appears.

## Performance

Tests run on Ubuntu 24.04 with Intel Core i7-8700K
Timing:
indexing dpdk@master
starting chat (loading repo index into the model)
answering question

## Example

Example output:


```
(.venv) kszonek@predator-ubuntu:~/workspace/third-party/dpdk$ python3 codi_ai/chat.py
Loading llama_index.core.storage.kvstore.simple_kvstore from ./repo_index/docstore.json.
Loading llama_index.core.storage.kvstore.simple_kvstore from ./repo_index/index_store.json.
Ask about your repo. Type 'exit' to quit.
> What is rte_ring
An RTE ring structure.
> how to create new rte_ring
To create a new `rte_ring`, you can use the `rte_ring_create` function. This function takes four parameters:

1. The name of the ring as a character string.
2. The count of elements in the ring.
3. The socket ID to allocate memory on.
4. Flags that control the behavior of the ring.

Here is an example of how you can create a new `rte_ring`:
```
struct rte_ring *ring = rte_ring_create("my_ring", 1024, socket_id, 0);
```
> Explain parameters for rte_ring_create
The `rte_ring_create` function is used to create a new ring with specified characteristics. The parameters required for this function are:

* `name`: This is a string that uniquely identifies the ring.
* `size`: This specifies the size of the ring in terms of elements it can hold.
* `flags`: These are flags that specify additional attributes for the ring, such as its synchronization type (e.g., single-producer or multi-producer).
* `num_parts`: This is the number of parts to divide the ring into. This parameter is only relevant if `flags` includes the `RTE_RING_CREATE_SPARSE` flag.
* `mz_name`: This is a string that specifies the name of the memory zone where the ring should be allocated.

These parameters are used by the `rte_ring_create` function to create and initialize a new ring.
>
```

