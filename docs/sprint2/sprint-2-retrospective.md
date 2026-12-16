# Sprint 2 Retrospective

## Marco

### What went well?

Compared to Sprint 1, as a team we placed considerably more importance on testing, documentation and the development process itself, rather than focusing almost exclusively on getting the system to work.

Introducing CI before continuing with the implementation of the additional features and services polishing was particularly useful. This allowed us to introduce changes with more confidence, especially when working on different branches that would eventually need to be integrated.

Another aspect that I consider an improvement was the evaluation of different implementation approaches. In my case, instead of assuming that a more sophisticated chunking or retrieval strategy would necessarily produce better results, I performed several experiments to identify their actual advantages and disadvantages. For my surprise, not all of these produced important the improvements, which was also useful to document.

Honestly, I am satisfied with the final integration. Being able to deploy the entire system from an empty environment and verify the interactions between components gave me considerably more confidence in the implementation than simply testing each service individually.

### What did not go so well?

As a team, even though we had a more organised backlog and clearer acceptance criteria, a considerable amount of work was still concentrated towards the end of the sprint.

I also spent more time than initially expected experimenting with retrieval and answer generation. While these experiments were useful, they were an important time investment.

Another problem was that some dependencies between our individual tasks became evident relatively late. Authentication, for example, introduced changes that affected the existing Chat integration test and answer evaluation script. There was no issue with that, but it was something we did not consider that much.

Lastly I noticed that, despite using GitHub more consistently than during Sprint 1, I did not always update the corresponding issues and specially the Scrum artefacts immediately after making progress.

### What would we do differently?

I would deffinetly introduce integration tests earlier and establish intermediate integration deadlines rather than leaving most of the complete system verification towards the end.

I would also define clearer stopping criteria for technical experiments. An improvement does not necessarily need to be pursued indefinitely, specially if there is not certainty there will be a significant improvement (I experienced it by first hand), particularly when other project requirements still need attention.

Regarding teamwork, I would encourage earlier discussions about changes to shared interfaces and architectural decisions.

## Moustafa

### What went well?

Compared to Sprint 1, I was able to contribute more to the implementation and testing of the system. I simplified the ingestion service, improved event handling through RabbitMQ and implemented user authentication. I was also happy that my changes were successfully integrated with the rest of the system and that all local tests passed

### What did not go so well?

A considerable amount of my work was completed towards the end of the sprint. Introducing authentication also affected some existing Chat tests, which required additional changes during integration.

### What would we do differently?

I would start implementation and integration earlier, make more frequent commits and communicate changes affecting other services sooner. I would also update GitHub issues and documentation more regularly throughout the sprint.

## Nazly

### What went well?
In comparison to Sprint 1, I had more time to improve and test the Extraction service instead of focusing on its functionality in isolation from the rest of the implementations.  I was also happy with how the frontend turned out since I already have some experience with HTML, CSS, and JavaScript. I could spend more time connecting the frontend to the other services. It was nice to finally see everyone's work come together through one interface. Additionally, I think we made better use of GitHub and reviewing each other's work compared to Sprint 1. 


### What did not go so well?
There were a few problems I ran into when connecting the frontend and the backend. Some of these could've been avoided if we had started putting everything together earlier. I also underestimated how much time it would take to get everything working together in unison. A lot of my work ended up being concentrated towards the end of the sprint, which left me with less time to make any additional features I wanted as an extra. 

### What would we do differently?
I'd start to connect the frontend to other services earlier so that we have more time to identify and fix the problem. I would always make sure my branch is updated regularly. There'd be automated tests instead of testing everything manually. Lastly, I would update my issues and documentation as soon as I finish a task besides leaving it all until im done with everything 
