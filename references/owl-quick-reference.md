# OWL Quick Reference (RDF/XML)

Copy-paste snippets for common OWL axioms, serialised as RDF/XML (root `<rdf:RDF>`, matching the template and example). Use the ontology's own IRI in place of `http://example.org/DOMAIN#`.

## Class declaration

```xml
<owl:Class rdf:about="http://example.org/DOMAIN#Animal">
    <rdfs:label xml:lang="en">Animal</rdfs:label>
    <rdfs:comment>Animals in the domain.</rdfs:comment>
</owl:Class>
```

## Subclass

```xml
<owl:Class rdf:about="http://example.org/DOMAIN#Dog">
    <rdfs:subClassOf rdf:resource="http://example.org/DOMAIN#Animal"/>
</owl:Class>
```

## Subclass with restriction (cardinality)

```xml
<owl:Class rdf:about="http://example.org/DOMAIN#Wine">
    <rdfs:subClassOf rdf:resource="http://example.org/DOMAIN#Beverage"/>
    <rdfs:subClassOf>
        <owl:Restriction>
            <owl:onProperty rdf:resource="http://example.org/DOMAIN#madeFromGrape"/>
            <owl:minCardinality rdf:datatype="http://www.w3.org/2001/XMLSchema#nonNegativeInteger">1</owl:minCardinality>
        </owl:Restriction>
    </rdfs:subClassOf>
</owl:Class>
```

## Subclass with fixed value (hasValue)

```xml
<owl:Class rdf:about="http://example.org/DOMAIN#WhiteWine">
    <rdfs:subClassOf rdf:resource="http://example.org/DOMAIN#Wine"/>
    <rdfs:subClassOf>
        <owl:Restriction>
            <owl:onProperty rdf:resource="http://example.org/DOMAIN#hasColor"/>
            <owl:hasValue>无色透明</owl:hasValue>
        </owl:Restriction>
    </rdfs:subClassOf>
</owl:Class>
```

## Disjoint classes (pairwise)

```xml
<owl:Class rdf:about="http://example.org/DOMAIN#RedWine">
    <owl:disjointWith rdf:resource="http://example.org/DOMAIN#WhiteWine"/>
</owl:Class>
```

## Disjoint classes (group, preferred for 3+)

```xml
<owl:AllDisjointClasses>
    <owl:members rdf:parseType="Collection">
        <rdf:Description rdf:about="http://example.org/DOMAIN#RedWine"/>
        <rdf:Description rdf:about="http://example.org/DOMAIN#WhiteWine"/>
        <rdf:Description rdf:about="http://example.org/DOMAIN#RoseWine"/>
    </owl:members>
</owl:AllDisjointClasses>
```

## Equivalent classes (synonyms)

```xml
<owl:Class rdf:about="http://example.org/DOMAIN#SecondLawOfThermodynamics">
    <owl:equivalentClass rdf:resource="http://example.org/DOMAIN#EntropyLaw"/>
</owl:Class>
```

## Object property with domain, range, inverse

```xml
<owl:ObjectProperty rdf:about="http://example.org/DOMAIN#producedBy">
    <rdfs:domain rdf:resource="http://example.org/DOMAIN#Wine"/>
    <rdfs:range rdf:resource="http://example.org/DOMAIN#Winery"/>
    <owl:inverseOf rdf:resource="http://example.org/DOMAIN#produces"/>
</owl:ObjectProperty>
```

## Datatype property

```xml
<owl:DatatypeProperty rdf:about="http://example.org/DOMAIN#hasYear">
    <rdfs:domain rdf:resource="http://example.org/DOMAIN#Wine"/>
    <rdfs:range rdf:resource="http://www.w3.org/2001/XMLSchema#integer"/>
</owl:DatatypeProperty>
```

## Enumerated datatype

```xml
<owl:DatatypeProperty rdf:about="http://example.org/DOMAIN#hasBody">
    <rdfs:range>
        <rdfs:Datatype>
            <owl:oneOf>
                <rdf:Description>
                    <rdf:type rdf:resource="http://www.w3.org/1999/02/22-rdf-syntax-ns#List"/>
                    <rdf:first>light</rdf:first>
                    <rdf:rest>
                        <rdf:Description>
                            <rdf:type rdf:resource="http://www.w3.org/1999/02/22-rdf-syntax-ns#List"/>
                            <rdf:first>medium</rdf:first>
                            <rdf:rest>
                                <rdf:Description>
                                    <rdf:type rdf:resource="http://www.w3.org/1999/02/22-rdf-syntax-ns#List"/>
                                    <rdf:first>full</rdf:first>
                                    <rdf:rest rdf:resource="http://www.w3.org/1999/02/22-rdf-syntax-ns#nil"/>
                                </rdf:Description>
                            </rdf:rest>
                        </rdf:Description>
                    </rdf:rest>
                </rdf:Description>
            </owl:oneOf>
        </rdfs:Datatype>
    </rdfs:range>
</owl:DatatypeProperty>
```

## Named individual (instance)

```xml
<owl:NamedIndividual rdf:about="http://example.org/DOMAIN#FeitianMoutai">
    <rdf:type rdf:resource="http://example.org/DOMAIN#Baijiu"/>
    <rdfs:label xml:lang="zh">飞天茅台</rdfs:label>
    <hasAlcohol rdf:datatype="http://www.w3.org/2001/XMLSchema#decimal">53.0</hasAlcohol>
    <producedBy rdf:resource="http://example.org/DOMAIN#KweichowMoutaiCo"/>
</owl:NamedIndividual>
```

## Standard XSD datatypes

`xsd:string`, `xsd:integer`, `xsd:decimal`, `xsd:float`, `xsd:boolean`,
`xsd:date`, `xsd:dateTime`, `xsd:anyURI`, `xsd:nonNegativeInteger`.
